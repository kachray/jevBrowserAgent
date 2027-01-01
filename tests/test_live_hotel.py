"""Offline tests for the hand-run live hotel script."""

from __future__ import annotations

import importlib.util
import io
import json
import sqlite3
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx
import pytest

from menu_browse.agent.decider_source import MODEL, PROMPT_VERSION
from menu_browse.agent.loop import FIELD_TEXT_CAP_REASON
from menu_browse.store.trace import TraceStore
from tests import test_hotel_run

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "live_hotel.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("live_hotel", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


live_hotel = _load_script()

TYPE_CITY = {"operation": "type_text", "type_text_target": "text_input: City"}
TICK_FREE_CANCELLATION = {
    "operation": "check",
    "check_target": "checkbox: Free cancellation",
}
UNTICK_FREE_CANCELLATION = {
    "operation": "uncheck",
    "uncheck_target": "checkbox: Free cancellation",
}
TICK_BREAKFAST = {
    "operation": "check",
    "check_target": "checkbox: Breakfast included",
}
CLICK_SEARCH = {"operation": "click", "click_target": "button: Search"}
CLICK_HARBOUR_HOUSE = {"operation": "click", "click_target": "link: Harbour House"}
DONE = {"operation": "done"}

FULL_SCRIPT = [
    TYPE_CITY,
    TICK_FREE_CANCELLATION,
    TICK_BREAKFAST,
    CLICK_SEARCH,
    CLICK_HARBOUR_HOUSE,
    DONE,
]


def _answer(choice: str, criteria: Sequence[str], confidence: float = 1.0):
    probabilities = {
        key: (1.0 if key == choice else 0.0) for key in criteria
    }
    return {
        "type": "choice",
        "choice": choice,
        "confidence": confidence,
        "probabilities": probabilities,
    }


def _reply(
    request: httpx.Request,
    entry: Mapping[str, str],
    *,
    usage: Mapping[str, int] | None = {"input_tokens": 100, "output_tokens": 20},
    confidence: float = 1.0,
) -> dict[str, Any]:
    body = json.loads(request.content)
    answers: dict[str, Any] = {}
    for name, question in body["questions"].items():
        wanted = entry.get(name)
        if wanted is None:
            choice = next(iter(question["criteria"]))
        elif name == "operation":
            choice = wanted
        else:
            matches = [
                key
                for key, description in question["criteria"].items()
                if description == wanted
            ]
            if len(matches) != 1:
                raise AssertionError(
                    f"{wanted!r} matched {len(matches)} options of {name}"
                )
            choice = matches[0]
        answers[name] = _answer(choice, list(question["criteria"]), confidence)
    reply: dict[str, Any] = {"model": "pplx-decider-v1.3", "answers": answers}
    if usage is not None:
        reply["usage"] = dict(usage)
    return reply


def _mock_factory(handler):
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    def factory() -> httpx.BaseTransport:
        return httpx.MockTransport(record)

    return factory, seen


def _scripted_factory(
    script: Sequence[Mapping[str, str]],
    *,
    confidence_first: float | None = None,
):
    pending = list(script)
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        if not pending:
            raise AssertionError("unexpected extra call")
        entry = pending.pop(0)
        confidence = (
            confidence_first
            if confidence_first is not None and not seen
            else 1.0
        )
        seen.append(request)
        return httpx.Response(200, json=_reply(request, entry, confidence=confidence))

    def factory() -> httpx.BaseTransport:
        return httpx.MockTransport(record)

    return factory, seen


def _run(page, factory, *, stream=None, sleeps=None):
    output = stream if stream is not None else io.StringIO()
    recorded = sleeps if sleeps is not None else []
    key = "test-key-123"
    code = live_hotel.run_live(
        page, key, inner_factory=factory, stream=output, sleep=recorded.append
    )
    return code, output.getvalue() if hasattr(output, "getvalue") else None


def test_full_passing_run(page) -> None:
    factory, seen = _scripted_factory(FULL_SCRIPT)

    code, output = _run(page, factory)

    assert code == 0
    assert len(seen) == 6
    assert "state=done steps=6" in output
    assert "the source suggested done" in output
    assert "passed=True failures=[]" in output
    assert "call 6" in output
    assert "status: 200" in output
    assert "input tokens: 100" in output
    assert "output tokens: 20" in output
    assert "price is unknown beyond NVIDIA's listed free endpoint" in output
    assert "estimated cost" not in output
    assert "raw reply body:" in output
    assert "confidence: 1.0" in output
    assert "test-key-123" not in output


@pytest.mark.parametrize(("status", "attempts"), [(401, 1), (429, 3), (529, 1)])
def test_error_status_ends_run_after_attempts(page, status, attempts) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"detail": "nope"})

    factory, seen = _mock_factory(handler)
    sleeps: list[float] = []

    code, output = _run(page, factory, sleeps=sleeps)

    assert code == 1
    assert len(seen) == attempts
    assert sleeps == ([1.0, 2.0] if attempts == 3 else [])
    assert f"call {attempts}" in output
    assert "state=error steps=1" in output
    assert f"the request failed with status {status}" in output
    assert f"status: {status}" in output
    assert "input tokens: unknown" in output
    assert "output tokens: unknown" in output
    assert "price is unknown beyond NVIDIA's listed free endpoint" in output
    assert "verifier:" in output


def test_at_most_ten_calls(page) -> None:
    script = [
        TICK_FREE_CANCELLATION if index % 2 == 0 else UNTICK_FREE_CANCELLATION
        for index in range(10)
    ]
    factory, seen = _scripted_factory(script)

    code, output = _run(page, factory)

    assert code == 1
    assert len(seen) == 10
    assert "state=blocked steps=10" in output
    assert "the step limit was reached" in output


@pytest.mark.parametrize("key", [None, "", "   "])
def test_empty_key_exits_before_browser_or_call(monkeypatch, capsys, key) -> None:
    def boom(*args, **kwargs):
        raise AssertionError("should not be called")

    if key is None:
        monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    else:
        monkeypatch.setenv("NVIDIA_API_KEY", key)
    monkeypatch.setattr(live_hotel, "sync_playwright", boom)
    monkeypatch.setattr(live_hotel.httpx, "HTTPTransport", boom)
    monkeypatch.setattr(live_hotel, "RecordingTransport", boom)

    code = live_hotel.main()

    captured = capsys.readouterr()
    assert code == 2
    assert captured.out.strip() != ""
    assert "NVIDIA_API_KEY" in captured.out


def test_key_never_appears_in_output(page) -> None:
    secret = "sk-unique-secret-value-98765"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": f"bad key {secret}"})

    factory, _ = _mock_factory(handler)

    output = io.StringIO()
    code = live_hotel.run_live(page, secret, inner_factory=factory, stream=output)
    text = output.getvalue()

    assert code == 1
    assert secret not in text
    assert "[redacted]" in text
    assert "Bearer" not in text
    assert "Authorization" not in text
    assert "call 1" in text


def test_reply_without_usage_prints_unknown(page) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_reply(request, TYPE_CITY, usage=None))

    factory, seen = _mock_factory(handler)

    code, output = _run(page, factory)

    assert code == 1
    assert len(seen) == 1
    assert "state=error steps=1" in output
    assert "the reply did not match the expected shape" in output
    assert "input tokens: unknown" in output
    assert "output tokens: unknown" in output
    assert "price is unknown beyond NVIDIA's listed free endpoint" in output
    assert "raw reply body:" in output


@pytest.mark.parametrize(
    ("error", "reason", "attempts"),
    [
        (httpx.ReadTimeout("slow"), "the request timed out", 3),
        (httpx.ConnectError("refused"), "the connection failed", 1),
    ],
)
def test_no_reply_is_reported(page, error, reason, attempts) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        error.request = request
        raise error

    factory, seen = _mock_factory(handler)
    sleeps: list[float] = []

    code, output = _run(page, factory, sleeps=sleeps)

    assert code == 1
    assert len(seen) == attempts
    assert sleeps == ([1.0, 2.0] if attempts == 3 else [])
    assert f"no reply ({type(error).__name__})" in output
    assert reason in output
    assert "input tokens: unknown" in output
    assert "price is unknown beyond NVIDIA's listed free endpoint" in output


def test_transient_error_then_success_continues_run(page) -> None:
    pending = list(FULL_SCRIPT)
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, json={"detail": "busy"})
        if calls == 2:
            return httpx.Response(500, json={"detail": "oops"})
        return httpx.Response(200, json=_reply(request, pending.pop(0)))

    factory, seen = _mock_factory(handler)
    sleeps: list[float] = []

    code, output = _run(page, factory, sleeps=sleeps)

    assert code == 0
    assert len(seen) == 8
    assert sleeps == [1.0, 2.0]
    assert "call 1" in output
    assert "call 2" in output
    assert "call 3" in output
    assert "status: 429" in output
    assert "status: 500" in output
    assert "status: 200" in output
    assert "state=done steps=6" in output
    assert "passed=True failures=[]" in output


def test_report_states_at_most_30_calls(page) -> None:
    assert live_hotel.MAX_CALLS == live_hotel.MAX_STEPS * 3 == 30
    factory, _ = _scripted_factory(FULL_SCRIPT)

    code, output = _run(page, factory)

    assert code == 0
    assert "calls: 6 of at most 30" in output


def test_no_price_constants_or_getpass_left() -> None:
    assert not hasattr(live_hotel, "estimate_cost")
    assert not hasattr(live_hotel, "getpass")
    assert not hasattr(live_hotel, "RATE_LABEL")


def test_confidence_below_threshold_printed_and_does_not_stop(page) -> None:
    factory, seen = _scripted_factory(FULL_SCRIPT, confidence_first=0.2)

    code, output = _run(page, factory)

    assert code == 0
    assert len(seen) == 6
    assert "state=done steps=6" in output
    assert "confidence: 0.2" in output


def test_non_ascii_output_does_not_crash(page) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "pplx-decider-v1.3",
                "answers": {},
                "usage": {"input_tokens": 5, "output_tokens": 1},
                "note": "Café — 東京",
            },
        )

    factory, _ = _mock_factory(handler)
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    stream._CHUNK_SIZE = 1

    code = live_hotel.run_live(
        page, "test-key-123", inner_factory=factory, stream=stream
    )
    stream.flush()
    output = raw.getvalue()

    assert code == 1
    assert output != b""


def test_route_serves_fixture_and_aborts_other_requests(page) -> None:
    page.route("**/*", live_hotel._serve_hotel)
    page.goto(live_hotel.HOTEL_URL)

    assert page.get_by_label("City").input_value() == ""
    result = page.evaluate(
        """async () => {
            try {
                await fetch("https://example.invalid/other");
                return "loaded";
            } catch (error) {
                return "aborted";
            }
        }"""
    )
    assert result == "aborted"


def test_constants_match_hotel_run() -> None:
    assert live_hotel.CITY == test_hotel_run.CITY
    assert live_hotel.FILTERS == test_hotel_run.FILTERS
    assert live_hotel.PROPERTY == test_hotel_run.PROPERTY
    assert live_hotel.GOAL == test_hotel_run.GOAL
    assert live_hotel.BLOCKLIST == test_hotel_run.BLOCKLIST
    assert live_hotel.MAX_INERT_STEPS == test_hotel_run.MAX_INERT_STEPS
    assert live_hotel.MAX_STEPS == 10


def test_key_is_stripped_before_use(monkeypatch) -> None:
    recorded: list[str] = []

    class FakePage:
        pass

    class FakeBrowser:
        def new_context(self):
            return self

        def new_page(self):
            return FakePage()

        def close(self):
            pass

    class FakePlaywright:
        class chromium:
            @staticmethod
            def launch(**kwargs):
                return FakeBrowser()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_run_live(page, api_key, **kwargs):
        recorded.append(api_key)
        return 0

    monkeypatch.setenv("NVIDIA_API_KEY", "  test-key-123  ")
    monkeypatch.setattr(live_hotel, "sync_playwright", FakePlaywright)
    monkeypatch.setattr(live_hotel, "run_live", fake_run_live)

    code = live_hotel.main()

    assert code == 0
    assert recorded == ["test-key-123"]


def test_live_run_with_db_path_writes_trace(page, tmp_path) -> None:
    factory, _ = _scripted_factory(FULL_SCRIPT)
    db_path = tmp_path / "trace.sqlite"
    store = TraceStore(db_path)
    try:
        code = live_hotel.run_live(
            page,
            "test-key-123",
            inner_factory=factory,
            stream=io.StringIO(),
            sleep=lambda _: None,
            db_path=db_path,
        )
        run_id = store.latest_record_run()
        run = store.run(run_id)
        calls = store.calls(run_id)
        events = store.events(run_id)
    finally:
        store.close()

    assert code == 0
    assert run.mode == "record"
    assert run.replay_of is None
    assert run.result_state == "done"
    assert run.result_steps == 6
    assert run.verifier_passed is True
    assert run.verifier_failures == []
    assert [call.seq for call in calls] == [1, 2, 3, 4, 5, 6, 7]
    helpers = [call for call in calls if call.kind == "field_text"]
    deciders = [call for call in calls if call.kind == "decider"]
    assert len(helpers) == 1
    assert helpers[0].seq == 2
    assert helpers[0].model is None
    assert helpers[0].prompt_version is None
    assert helpers[0].request == {"goal": live_hotel.GOAL, "label": "City"}
    assert helpers[0].reply == {"text": live_hotel.CITY}
    assert helpers[0].input_tokens is None
    assert helpers[0].error is None
    assert len(deciders) == 6
    for call in deciders:
        assert call.model == MODEL
        assert call.prompt_version == PROMPT_VERSION
        assert call.input_tokens == 100
        assert call.output_tokens == 20
        assert call.status is None
        assert call.error is None
        assert call.retryable is None
    assert [event.seq for event in events] == list(range(1, len(events) + 1))
    assert [(event.step, event.kind) for event in events] == [
        (1, "observe"),
        (1, "choose"),
        (1, "field_text"),
        (1, "act"),
        (2, "observe"),
        (2, "choose"),
        (2, "act"),
        (3, "observe"),
        (3, "choose"),
        (3, "act"),
        (4, "observe"),
        (4, "choose"),
        (4, "act"),
        (5, "observe"),
        (5, "choose"),
        (5, "act"),
        (6, "observe"),
        (6, "choose"),
    ]
    assert "Lisbon" not in repr([event.data for event in events])


def test_live_trace_contains_no_key(page, tmp_path) -> None:
    factory, _ = _scripted_factory(FULL_SCRIPT)
    db_path = tmp_path / "trace.sqlite"

    code = live_hotel.run_live(
        page,
        "test-key-123",
        inner_factory=factory,
        stream=io.StringIO(),
        sleep=lambda _: None,
        db_path=db_path,
    )

    assert code == 0
    connection = sqlite3.connect(db_path)
    try:
        dumped = " ".join(
            str(value)
            for table in ("runs", "calls", "events")
            for row in connection.execute(f"SELECT * FROM {table}")
            for value in row
        )
        event_data = " ".join(
            str(row[0]) for row in connection.execute("SELECT data FROM events")
        )
    finally:
        connection.close()
    assert "test-key-123" not in dumped
    assert "Authorization" not in dumped
    assert "Bearer" not in dumped
    assert "Lisbon" not in event_data


def test_live_run_respects_helper_cap(page, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(live_hotel, "MAX_FIELD_TEXT_CALLS", 0)
    factory, seen = _scripted_factory(FULL_SCRIPT)
    db_path = tmp_path / "trace.sqlite"
    store = TraceStore(db_path)
    try:
        code = live_hotel.run_live(
            page,
            "test-key-123",
            inner_factory=factory,
            stream=io.StringIO(),
            sleep=lambda _: None,
            db_path=db_path,
        )
        run_id = store.latest_record_run()
        run = store.run(run_id)
        events = store.events(run_id)
    finally:
        store.close()

    assert code == 1
    assert len(seen) == 1
    assert run.result_state == "blocked"
    assert run.result_steps == 1
    assert run.result_reason == FIELD_TEXT_CAP_REASON
    field_events = [event for event in events if event.kind == "field_text"]
    assert [event.data for event in field_events] == [
        {"index": 0, "outcome": "capped", "reason": FIELD_TEXT_CAP_REASON}
    ]


def test_helper_cap_constant() -> None:
    assert live_hotel.MAX_FIELD_TEXT_CALLS == 3
