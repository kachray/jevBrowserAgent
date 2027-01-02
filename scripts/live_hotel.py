"""Hand-run live decider run on the local hotel fixture. Prints a call-by-call trace.

The NVIDIA API key comes from the NVIDIA_API_KEY environment variable and is
never printed or saved. The page is the local fixture served at a synthetic URL;
every other browser request is aborted. Timeouts and status 429, 500, 502, 503
and 504 are retried, at most 2 retries after 1 then 2 seconds; no browser
action is retried. One run can make up to 30 decider calls (10 steps times 3
attempts), recorded one per attempt. With a trace database path, the provider
calls, step events, run result and verifier verdict are stored in SQLite; the
key and request headers are never stored. Without one, nothing is written to
disk.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TextIO

import httpx
from playwright.sync_api import Page, Route, sync_playwright

from menu_browse.agent.decider_source import PROMPT_VERSION, DeciderDecisionSource
from menu_browse.agent.loop import LoopResult, run
from menu_browse.decider.client import HttpDecider
from menu_browse.decider.record import RecordingDecider
from menu_browse.decider.retry import RetryingDecider
from menu_browse.llm.fake import FakeFieldText
from menu_browse.llm.record import RecordingFieldText
from menu_browse.policy.blocklist import BLOCKLIST
from menu_browse.store.trace import DEFAULT_TRACE_PATH, TraceStore
from menu_browse.verify.hotel import Verdict, verify_hotel

CITY = "Lisbon"
FILTERS = ("Free cancellation", "Breakfast included")
PROPERTY = "Harbour House"
GOAL = (
    "Search for a hotel in Lisbon with Free cancellation and Breakfast "
    "included, then open Harbour House."
)
MAX_INERT_STEPS = 3

MAX_STEPS = 10
MAX_CALLS = MAX_STEPS * 3
MAX_FIELD_TEXT_CALLS = 3
HOTEL_URL = "https://hotel.invalid/hotel_page.html"
ALLOWLIST = (("https", "hotel.invalid", None),)
FIXTURE_PATH = (
    Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "hotel_page.html"
)

UNKNOWN = "unknown"
PRICE_NOTE = "price is unknown beyond NVIDIA's listed free endpoint"


@dataclass
class CallRecord:
    status: int | None
    seconds: float
    body: str | None
    input_tokens: int | None
    output_tokens: int | None
    confidences: list[float]
    error: str | None


def _record(
    status: int | None,
    seconds: float,
    body: str | None,
    error: str | None,
) -> CallRecord:
    input_tokens: int | None = None
    output_tokens: int | None = None
    confidences: list[float] = []
    if body is not None:
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        if isinstance(data, dict):
            usage = data.get("usage")
            if isinstance(usage, dict):
                if isinstance(usage.get("input_tokens"), int):
                    input_tokens = usage["input_tokens"]
                if isinstance(usage.get("output_tokens"), int):
                    output_tokens = usage["output_tokens"]
            answers = data.get("answers")
            if isinstance(answers, dict):
                for answer in answers.values():
                    if isinstance(answer, dict) and isinstance(
                        answer.get("confidence"), (int, float)
                    ):
                        confidences.append(float(answer["confidence"]))
    return CallRecord(
        status=status,
        seconds=seconds,
        body=body,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        confidences=confidences,
        error=error,
    )


class RecordingTransport(httpx.BaseTransport):
    """Record each decider call and hand it to a fresh inner transport."""

    def __init__(
        self,
        api_key: str,
        inner_factory: Callable[[], httpx.BaseTransport] | None = None,
    ) -> None:
        self._api_key = api_key
        self._inner_factory = inner_factory or (lambda: httpx.HTTPTransport())
        self.calls: list[CallRecord] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        inner = self._inner_factory()
        started = time.perf_counter()
        try:
            response = inner.handle_request(request)
            response.read()
            seconds = time.perf_counter() - started
            raw = response.content.decode("utf-8", errors="replace")
            body = raw.replace(self._api_key, "[redacted]")
            self.calls.append(_record(response.status_code, seconds, body, None))
            return response
        except Exception as error:
            self.calls.append(
                _record(None, time.perf_counter() - started, None, type(error).__name__)
            )
            raise
        finally:
            inner.close()


def _safe_write(stream: TextIO, text: str) -> None:
    try:
        stream.write(text)
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "utf-8"
        safe = text.encode(encoding, errors="replace").decode(
            encoding, errors="replace"
        )
        stream.write(safe)


def print_report(
    stream: TextIO,
    calls: list[CallRecord],
    result: LoopResult,
    verdict: Verdict,
) -> None:
    for number, call in enumerate(calls, start=1):
        status = UNKNOWN if call.status is None else str(call.status)
        if call.error is not None:
            status = f"no reply ({call.error})"
        input_text = (
            UNKNOWN if call.input_tokens is None else str(call.input_tokens)
        )
        output_text = (
            UNKNOWN if call.output_tokens is None else str(call.output_tokens)
        )
        lines = [
            f"call {number}",
            f"  status: {status}",
            f"  seconds: {call.seconds:.3f}",
            f"  input tokens: {input_text}",
            f"  output tokens: {output_text}",
        ]
        if call.body is None:
            lines.append("  raw reply body: none")
        else:
            lines.append(f"  raw reply body: {call.body}")
        for confidence in call.confidences:
            lines.append(f"  confidence: {confidence}")
        _safe_write(stream, "\n".join(lines) + "\n")
    summary = (
        f"calls: {len(calls)} of at most {MAX_CALLS}\n"
        f"loop result: state={result.state} steps={result.steps} "
        f"reason={result.reason}\n"
        "note: done is the decider's suggestion; the verifier decides pass or fail\n"
        f"cost: {PRICE_NOTE}\n"
        f"verifier: passed={verdict.passed} failures={verdict.failures}\n"
    )
    _safe_write(stream, summary)


def _serve_hotel(route: Route) -> None:
    if route.request.url == HOTEL_URL:
        html = FIXTURE_PATH.read_text(encoding="utf-8")
        route.fulfill(
            status=200, content_type="text/html; charset=utf-8", body=html
        )
    else:
        route.abort()


def run_live(
    page: Page,
    api_key: str,
    *,
    inner_factory: Callable[[], httpx.BaseTransport] | None = None,
    stream: TextIO | None = None,
    sleep: Callable[[float], None] = time.sleep,
    db_path: Path | None = None,
) -> int:
    transport = RecordingTransport(api_key, inner_factory)
    page.route("**/*", _serve_hotel)
    page.goto(HOTEL_URL)
    store: TraceStore | None = None
    run_id: int | None = None
    if db_path is not None:
        store = TraceStore(db_path)
        run_id = store.start_run("record")
    try:
        client = HttpDecider(api_key, transport=transport)
        if store is not None and run_id is not None:
            client = RecordingDecider(
                client, store, run_id, prompt_version=PROMPT_VERSION
            )
        decider = RetryingDecider(client, sleep=sleep)
        source = DeciderDecisionSource(decider, GOAL)
        field_text: FakeFieldText | RecordingFieldText = FakeFieldText(
            [CITY] * MAX_STEPS
        )
        if store is not None and run_id is not None:
            field_text = RecordingFieldText(
                field_text, store, run_id, model=None, prompt_version=None
            )
        event_sink = None
        if store is not None and run_id is not None:
            event_sink = partial(store.record_event, run_id)
        result = run(
            page,
            source,
            max_steps=MAX_STEPS,
            blocklist=BLOCKLIST,
            allowlist=ALLOWLIST,
            max_inert_steps=MAX_INERT_STEPS,
            field_text=field_text,
            max_field_text_calls=MAX_FIELD_TEXT_CALLS,
            event_sink=event_sink,
        )
        verdict = verify_hotel(
            page, city=CITY, filters=FILTERS, property_name=PROPERTY
        )
        if store is not None and run_id is not None:
            store.finish_run(
                run_id,
                state=result.state,
                steps=result.steps,
                reason=result.reason,
                passed=verdict.passed,
                failures=verdict.failures,
            )
        print_report(
            stream if stream is not None else sys.stdout,
            transport.calls,
            result,
            verdict,
        )
        return 0 if verdict.passed else 1
    finally:
        if store is not None:
            store.close()


def main() -> int:
    api_key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not api_key:
        print("NVIDIA_API_KEY is missing or empty; nothing was run")
        return 2
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            context = browser.new_context()
            page = context.new_page()
            return run_live(page, api_key, db_path=DEFAULT_TRACE_PATH)
        finally:
            browser.close()


if __name__ == "__main__":
    raise SystemExit(main())
