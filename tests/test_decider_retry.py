"""RetryingDecider: retry only transient decider client errors, offline."""

from __future__ import annotations

import ast
from pathlib import Path

import httpx
import pytest

from menu_browse.agent.decider_source import DeciderDecisionSource
from menu_browse.agent.loop import DecisionError
from menu_browse.decider.client import DeciderClientError, HttpDecider
from menu_browse.decider.contract import (
    ChoiceAnswer,
    ChoiceQuestion,
    DecisionRequest,
    DecisionResponse,
    Usage,
)
from menu_browse.decider.retry import RetryingDecider
from menu_browse.snapshot import Page, Snapshot

KEY = "test-key"
MODEL = "perplexity-ai/pplx-decider-v1.3"
GOAL = "Find a room"


def _request() -> DecisionRequest:
    return DecisionRequest(
        model=MODEL,
        state={"goal": GOAL, "url": "https://example.test/"},
        questions={
            "operation": ChoiceQuestion(
                type="choice",
                instructions="Pick the next step.",
                criteria={"click": "click it", "done": "met"},
            )
        },
    )


def _response() -> DecisionResponse:
    return DecisionResponse(
        model=MODEL,
        answers={
            "operation": ChoiceAnswer(
                type="choice",
                choice="done",
                confidence=1.0,
                probabilities={"click": 0.0, "done": 1.0},
            )
        },
        usage=Usage(input_tokens=10, output_tokens=2),
    )


class ScriptedClient:
    def __init__(self, outcomes: list[object]) -> None:
        self._outcomes = outcomes
        self.calls = 0

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        outcome = self._outcomes[min(self.calls, len(self._outcomes) - 1)]
        self.calls += 1
        if isinstance(outcome, Exception):
            raise outcome
        assert isinstance(outcome, DecisionResponse)
        return outcome


def test_success_first_attempt() -> None:
    sleeps: list[float] = []
    inner = ScriptedClient([_response()])
    wrapper = RetryingDecider(inner, sleep=sleeps.append)

    result = wrapper.ask(_request())

    assert result == _response()
    assert inner.calls == 1
    assert sleeps == []


def test_retryable_error_then_success() -> None:
    sleeps: list[float] = []
    inner = ScriptedClient(
        [DeciderClientError("busy", retryable=True), _response()]
    )
    wrapper = RetryingDecider(inner, sleep=sleeps.append)

    result = wrapper.ask(_request())

    assert result == _response()
    assert inner.calls == 2
    assert sleeps == [1.0]


def test_retryable_error_exhausts_retries() -> None:
    sleeps: list[float] = []
    errors = [
        DeciderClientError("first", retryable=True),
        DeciderClientError("second", retryable=True),
        DeciderClientError("third", retryable=True),
    ]
    inner = ScriptedClient(list(errors))
    wrapper = RetryingDecider(inner, sleep=sleeps.append)

    with pytest.raises(DeciderClientError) as excinfo:
        wrapper.ask(_request())

    assert excinfo.value is errors[-1]
    assert str(excinfo.value) == "third"
    assert inner.calls == 3
    assert sleeps == [1.0, 2.0]


def test_non_retryable_error_not_retried() -> None:
    sleeps: list[float] = []
    error = DeciderClientError("the request failed with status 529")
    inner = ScriptedClient([error])
    wrapper = RetryingDecider(inner, sleep=sleeps.append)

    with pytest.raises(DeciderClientError) as excinfo:
        wrapper.ask(_request())

    assert excinfo.value is error
    assert inner.calls == 1
    assert sleeps == []


def _http_handler(kind: str, value: int | None):
    def handle(request: httpx.Request) -> httpx.Response:
        if kind == "timeout":
            raise httpx.ReadTimeout("slow", request=request)
        if kind == "connect":
            raise httpx.ConnectError("refused", request=request)
        if kind == "json":
            return httpx.Response(200, content=b"not json")
        if kind == "shape":
            return httpx.Response(200, json={"model": MODEL})
        assert value is not None
        return httpx.Response(value, json={"detail": "nope"})

    return handle


@pytest.mark.parametrize(
    ("kind", "value", "message"),
    [
        ("status", 429, "the request failed with status 429"),
        ("status", 500, "the request failed with status 500"),
        ("status", 502, "the request failed with status 502"),
        ("status", 503, "the request failed with status 503"),
        ("status", 504, "the request failed with status 504"),
        ("timeout", None, "the request timed out"),
    ],
)
def test_transient_http_failures_retried(
    kind: str, value: int | None, message: str
) -> None:
    calls = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _http_handler(kind, value)(request)

    sleeps: list[float] = []
    wrapper = RetryingDecider(
        HttpDecider(KEY, transport=httpx.MockTransport(handle)),
        sleep=sleeps.append,
    )

    with pytest.raises(DeciderClientError) as excinfo:
        wrapper.ask(_request())

    assert calls == 3
    assert sleeps == [1.0, 2.0]
    assert str(excinfo.value) == message


@pytest.mark.parametrize(
    ("kind", "value", "message"),
    [
        ("status", 400, "the request failed with status 400"),
        ("status", 401, "the request failed with status 401"),
        ("status", 403, "the request failed with status 403"),
        ("status", 422, "the request failed with status 422"),
        ("status", 529, "the request failed with status 529"),
        ("status", 302, "the request failed with status 302"),
        ("connect", None, "the connection failed"),
        ("json", None, "the reply was not valid JSON"),
        ("shape", None, "the reply did not match the expected shape"),
    ],
)
def test_other_failures_not_retried(
    kind: str, value: int | None, message: str
) -> None:
    calls = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _http_handler(kind, value)(request)

    sleeps: list[float] = []
    wrapper = RetryingDecider(
        HttpDecider(KEY, transport=httpx.MockTransport(handle)),
        sleep=sleeps.append,
    )

    with pytest.raises(DeciderClientError) as excinfo:
        wrapper.ask(_request())

    assert calls == 1
    assert sleeps == []
    assert str(excinfo.value) == message


def test_source_turns_exhausted_retry_into_decision_error() -> None:
    sleeps: list[float] = []
    inner = ScriptedClient(
        [DeciderClientError("the request timed out", retryable=True)]
    )
    wrapper = RetryingDecider(inner, sleep=sleeps.append)
    source = DeciderDecisionSource(wrapper, GOAL)
    snapshot = Snapshot(
        page=Page(url="https://example.test/", title="Example", text_summary=""),
        controls=[],
        fingerprint="sha256:" + "0" * 64,
        control_count=0,
    )

    with pytest.raises(DecisionError) as excinfo:
        source.choose(snapshot)

    assert str(excinfo.value) == "the request timed out"
    assert isinstance(excinfo.value.__cause__, DeciderClientError)
    assert inner.calls == 3
    assert sleeps == [1.0, 2.0]


def test_decider_retry_imports_no_agent_or_browser() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "menu_browse"
        / "decider"
        / "retry.py"
    )
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.append(node.module)
    assert imported
    assert not any(
        name.startswith(("menu_browse.agent", "menu_browse.browser"))
        for name in imported
    )
