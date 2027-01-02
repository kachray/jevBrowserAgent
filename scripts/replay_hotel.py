"""Offline replay of the latest recorded hotel run. No API key is read.

Reads the most recent recorded run from the trace database, serves the local
hotel fixture, and answers every decider and text helper call from the stored
trace. Runs the same loop and verifier as the live script; the replay's own
verdict and unused-call check decide the exit code.

Exit codes: 0 replay passed, every recorded call was used and the final state
is not "error", 1 replay failed, ended in "error" or left recorded calls unused,
2 the database is missing or has no recorded run.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from playwright.sync_api import Page, sync_playwright

from menu_browse.agent.decider_source import PROMPT_VERSION, DeciderDecisionSource
from menu_browse.agent.loop import run
from menu_browse.decider.replay import ReplayDecider
from menu_browse.decider.retry import RetryingDecider
from menu_browse.llm.replay import ReplayFieldText
from menu_browse.store.replay import UNUSED_REASON, ReplayCursor
from menu_browse.store.trace import DEFAULT_TRACE_PATH, TraceStore
from menu_browse.verify.hotel import verify_hotel


def _load_live_hotel():
    name = "live_hotel"
    if name in sys.modules:
        return sys.modules[name]
    path = Path(__file__).with_name("live_hotel.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


live_hotel = _load_live_hotel()


def run_replay(
    page: Page,
    store: TraceStore,
    record_run_id: int,
    *,
    stream: TextIO | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    output = stream if stream is not None else sys.stdout
    cursor = ReplayCursor(store.calls(record_run_id))
    recorded = store.run(record_run_id)
    replay_run_id = store.start_run("replay", replay_of=record_run_id)
    page.route("**/*", live_hotel._serve_hotel)
    page.goto(live_hotel.HOTEL_URL)
    decider = RetryingDecider(
        ReplayDecider(cursor, prompt_version=PROMPT_VERSION), sleep=sleep
    )
    source = DeciderDecisionSource(decider, live_hotel.GOAL)
    field_text = ReplayFieldText(cursor, model=None, prompt_version=None)
    result = run(
        page,
        source,
        max_steps=live_hotel.MAX_STEPS,
        blocklist=live_hotel.BLOCKLIST,
        allowlist=live_hotel.ALLOWLIST,
        max_inert_steps=live_hotel.MAX_INERT_STEPS,
        field_text=field_text,
        max_field_text_calls=live_hotel.MAX_FIELD_TEXT_CALLS,
    )
    verdict = verify_hotel(
        page,
        city=live_hotel.CITY,
        filters=live_hotel.FILTERS,
        property_name=live_hotel.PROPERTY,
    )
    unused = cursor.unused()
    state = result.state
    steps = result.steps
    reason = result.reason
    if unused != 0 and state != "error":
        state = "error"
        reason = UNUSED_REASON
    store.finish_run(
        replay_run_id,
        state=state,
        steps=steps,
        reason=reason,
        passed=verdict.passed,
        failures=verdict.failures,
    )
    lines = [
        f"replay of run {record_run_id}",
        f"calls recorded: {len(store.calls(record_run_id))}",
        (
            f"loop result: state={state} steps={steps} "
            f"reason={reason}"
        ),
        "note: done is the decider's suggestion; the verifier decides pass or fail",
        f"verifier: passed={verdict.passed} failures={verdict.failures}",
        (
            f"recorded verifier (comparison only): passed={recorded.verifier_passed} "
            f"failures={recorded.verifier_failures}"
        ),
    ]
    if unused != 0:
        lines.append(f"replay error: {UNUSED_REASON} ({unused} left)")
    live_hotel._safe_write(output, "\n".join(lines) + "\n")
    return 0 if verdict.passed and unused == 0 and state != "error" else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay the latest recorded hotel run")
    parser.add_argument("--db", type=Path, default=DEFAULT_TRACE_PATH)
    args = parser.parse_args(argv)
    if not args.db.exists():
        print(f"trace database not found: {args.db}")
        return 2
    store = TraceStore(args.db)
    try:
        try:
            record_run_id = store.latest_record_run()
        except LookupError as error:
            print(f"nothing to replay: {error}")
            return 2
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                context = browser.new_context()
                page = context.new_page()
                return run_replay(page, store, record_run_id)
            finally:
                browser.close()
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
