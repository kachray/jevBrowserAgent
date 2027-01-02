"""Regenerate the committed synthetic hotel demo recording. No API key is read.

The recording is synthetic: every decider call is answered by FakeDecider and
every text helper call by FakeFieldText. It is not model output. The page is
the local fixture served at the synthetic HOTEL_URL; every other browser
request is aborted. No network call is made and nothing under traces/ is read.

Each run deletes the target database first, so repeating the command leaves
one run, not a growing history. The command line has no path option: it only
rewrites demo/hotel.sqlite, so a mistyped path cannot destroy a real trace.

Exit codes: 0 the verifier passed and the recording was written, 1 the
verifier failed or the scripted run ended in error.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from collections.abc import Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import TextIO

from playwright.sync_api import Page, sync_playwright

from menu_browse.agent.decider_source import (
    OPERATION,
    PROMPT_VERSION,
    DeciderDecisionSource,
)
from menu_browse.agent.loop import run
from menu_browse.decider.contract import DecisionRequest, DecisionResponse
from menu_browse.decider.fake import FakeDecider
from menu_browse.decider.record import RecordingDecider
from menu_browse.llm.fake import FakeFieldText
from menu_browse.llm.record import RecordingFieldText
from menu_browse.store.trace import TraceStore
from menu_browse.verify.hotel import verify_hotel

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "demo" / "hotel.sqlite"

# Description picks, mapped to the offered option ids on each request.
SCRIPT: tuple[Mapping[str, str], ...] = (
    {"operation": "type_text", "type_text_target": "text_input: City"},
    {"operation": "check", "check_target": "checkbox: Free cancellation"},
    {"operation": "check", "check_target": "checkbox: Breakfast included"},
    {"operation": "click", "click_target": "button: Search"},
    {"operation": "click", "click_target": "link: Harbour House"},
    {"operation": "done"},
)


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


class _MappedDecider:
    """Turn description picks into offered option ids, then defer to FakeDecider."""

    def __init__(self, script: Sequence[Mapping[str, str]]) -> None:
        self._script = list(script)

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        entry = self._script.pop(0)
        picks: dict[str, str] = {}
        for name, question in request.questions.items():
            wanted = entry.get(name)
            if wanted is None:
                picks[name] = next(iter(question.criteria))
            elif name == OPERATION:
                picks[name] = wanted
            else:
                matches = [
                    key
                    for key, description in question.criteria.items()
                    if description == wanted
                ]
                if len(matches) != 1:
                    raise AssertionError(
                        f"{wanted!r} matched {len(matches)} options of {name}"
                    )
                picks[name] = matches[0]
        return FakeDecider([picks]).ask(request)


def record_demo(
    page: Page,
    out_path: Path,
    *,
    stream: TextIO | None = None,
) -> int:
    output = stream if stream is not None else sys.stdout
    out_path.unlink(missing_ok=True)
    store = TraceStore(out_path)
    try:
        run_id = store.start_run("record")
        page.route("**/*", live_hotel._serve_hotel)
        page.goto(live_hotel.HOTEL_URL)
        decider = RecordingDecider(
            _MappedDecider(SCRIPT), store, run_id, prompt_version=PROMPT_VERSION
        )
        source = DeciderDecisionSource(decider, live_hotel.GOAL)
        field_text = RecordingFieldText(
            FakeFieldText([live_hotel.CITY] * live_hotel.MAX_STEPS),
            store,
            run_id,
            model=None,
            prompt_version=None,
        )
        result = run(
            page,
            source,
            max_steps=live_hotel.MAX_STEPS,
            blocklist=live_hotel.BLOCKLIST,
            allowlist=live_hotel.ALLOWLIST,
            max_inert_steps=live_hotel.MAX_INERT_STEPS,
            field_text=field_text,
            max_field_text_calls=live_hotel.MAX_FIELD_TEXT_CALLS,
            event_sink=partial(store.record_event, run_id),
        )
        verdict = verify_hotel(
            page,
            city=live_hotel.CITY,
            filters=live_hotel.FILTERS,
            property_name=live_hotel.PROPERTY,
        )
        store.finish_run(
            run_id,
            state=result.state,
            steps=result.steps,
            reason=result.reason,
            passed=verdict.passed,
            failures=verdict.failures,
        )
        lines = [
            "synthetic demo recording: FakeDecider and FakeFieldText, not model output",
            f"wrote: {out_path}",
            f"calls: {len(store.calls(run_id))}",
            (
                f"loop result: state={result.state} steps={result.steps} "
                f"reason={result.reason}"
            ),
            f"verifier: passed={verdict.passed} failures={verdict.failures}",
        ]
        live_hotel._safe_write(output, "\n".join(lines) + "\n")
        return 0 if verdict.passed and result.state != "error" else 1
    finally:
        store.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Regenerate the synthetic hotel demo recording"
    )
    parser.parse_args(argv)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            context = browser.new_context()
            page = context.new_page()
            return record_demo(page, DEFAULT_OUT)
        finally:
            browser.close()


if __name__ == "__main__":
    raise SystemExit(main())
