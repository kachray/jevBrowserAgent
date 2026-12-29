"""Tests for recording and replaying decider calls."""

from __future__ import annotations

import io
import json
from pathlib import Path

import httpx
import pytest

from menu_browse.agent.decider_source import MODEL, PROMPT_VERSION
from menu_browse.decider.client import DeciderClientError, HttpDecider
from menu_browse.decider.contract import (
    ChoiceAnswer,
    DecisionRequest,
    DecisionResponse,
    Usage,
)
from menu_browse.decider.record import RecordingDecider
from menu_browse.decider.replay import ReplayDecider
from menu_browse.decider.retry import RetryingDecider
from menu_browse.store.replay import (
    MISMATCH_REASON,
    MISSING_REASON,
    ReplayCursor,
)
from menu_browse.store.trace import TraceStore


def _request(
    *,
    model: str = MODEL,
    state: dict[str, object] | None = None,
    questions: dict[str, object] | None = None,
) -> DecisionRequest:
    return DecisionRequest(
        model=model,
        state=state if state is not None else {"goal": "find a hotel"},
        questions=questions
        if questions is not None
        else {
            "operation": {
                "type": "choice",
                "criteria": {"click": "c", "done": "d"},
            }
        },
    )


def _response() -> DecisionResponse:
    return DecisionResponse(
        model="pplx-decider-v1.3",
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


def _reply_body(request: httpx.Request) -> dict[str, object]:
    body = json.loads(request.content)
    criteria = list(body["questions"]["operation"]["criteria"])
    return {
        "model": "pplx-decider-v1.3",
        "answers": {
            "operation": {
                "type": "choice",
                "choice": "done",
                "confidence": 1.0,
                "probabilities": {
                    key: (1.0 if key == "done" else 0.0) for key in criteria
                },
            }
        },
        "usage": {"input_tokens": 10, "output_tokens": 2},
    }


class _ScriptedTransport:
    """Return scripted statuses, then a valid reply body."""

    def __init__(self, statuses: list[int]) -> None:
        self._statuses = list(statuses)
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        status = self._statuses.pop(0) if self._statuses else 200
        if status != 200:
            return httpx.Response(status, json={"detail": "x"})
        return httpx.Response(200, json=_reply_body(request))


def _record(
    store: TraceStore, statuses: list[int], *, prompt_version: str = PROMPT_VERSION
) -> tuple[int, list[float], list[DeciderClientError]]:
    run_id = store.start_run("record")
    transport = _ScriptedTransport(statuses)
    client = HttpDecider(
        "sk-test-key-123", transport=httpx.MockTransport(transport.handler)
    )
    recording = RecordingDecider(
        client, store, run_id, prompt_version=prompt_version
    )
    sleeps: list[float] = []
    retrying = RetryingDecider(recording, sleep=sleeps.append)
    errors: list[DeciderClientError] = []
    try:
        retrying.ask(_request())
    except DeciderClientError as error:
        errors.append(error)
    return run_id, sleeps, errors


def _replay(
    store: TraceStore,
    run_id: int,
    *,
    prompt_version: str = PROMPT_VERSION,
) -> tuple[DecisionResponse | None, list[float], list[str]]:
    replay_sleeps: list[float] = []
    retrying = RetryingDecider(
        ReplayDecider(
            ReplayCursor(store.calls(run_id)), prompt_version=prompt_version
        ),
        sleep=replay_sleeps.append,
    )
    messages: list[str] = []
    try:
        response: DecisionResponse | None = retrying.ask(_request())
    except DeciderClientError as error:
        response = None
        messages.append(str(error))
        assert error.retryable is False
    return response, replay_sleeps, messages


def test_record_stores_each_attempt(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id, sleeps, errors = _record(store, [429, 500, 200])

    calls = store.calls(run_id)
    assert sleeps == [1.0, 2.0]
    assert errors == []
    assert len(calls) == 3
    assert [call.seq for call in calls] == [1, 2, 3]
    assert [call.status for call in calls] == [429, 500, None]
    assert [call.error for call in calls] == [
        "the request failed with status 429",
        "the request failed with status 500",
        None,
    ]
    assert [call.retryable for call in calls] == [True, True, None]
    assert calls[-1].reply is not None
    assert calls[-1].input_tokens == 10
    assert calls[-1].output_tokens == 2
    assert calls[-1].kind == "decider"
    assert calls[-1].model == MODEL
    assert calls[-1].prompt_version == PROMPT_VERSION
    store.close()


def test_replay_serves_success_after_recorded_failures(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id, _, _ = _record(store, [429, 500, 200])

    response, replay_sleeps, messages = _replay(store, run_id)

    assert response == _response()
    assert replay_sleeps == []
    assert messages == []
    store.close()


def test_replay_serves_final_failure_after_exhausted_retries(
    tmp_path: Path,
) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id, sleeps, errors = _record(store, [429, 429, 429])

    assert sleeps == [1.0, 2.0]
    assert [str(error) for error in errors] == [
        "the request failed with status 429"
    ]

    response, replay_sleeps, messages = _replay(store, run_id)

    assert response is None
    assert replay_sleeps == []
    assert messages == ["the request failed with status 429"]
    store.close()


def test_529_is_recorded_once_and_not_retried(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id, sleeps, errors = _record(store, [529])

    calls = store.calls(run_id)
    assert sleeps == []
    assert len(calls) == 1
    assert calls[0].status == 529
    assert calls[0].retryable is False
    assert [str(error) for error in errors] == [
        "the request failed with status 529"
    ]

    response, replay_sleeps, messages = _replay(store, run_id)

    assert response is None
    assert replay_sleeps == []
    assert messages == ["the request failed with status 529"]
    store.close()


def _stored(tmp_path: Path, request: DecisionRequest) -> tuple[TraceStore, int]:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    request_dict = request.model_dump(mode="json")
    from menu_browse.store.trace import RecordedCall

    call = RecordedCall(
        seq=0,
        kind="decider",
        model=request.model,
        prompt_version=PROMPT_VERSION,
        request=request_dict,
        reply=_response().model_dump(mode="json"),
        status=None,
        seconds=0.1,
        input_tokens=10,
        output_tokens=2,
        error=None,
        retryable=None,
    )
    store.record_call(run_id, call)
    return store, run_id


def _ask(store: TraceStore, run_id: int, request: DecisionRequest, **kwargs):
    decider = ReplayDecider(
        ReplayCursor(store.calls(run_id)),
        prompt_version=kwargs.get("prompt_version", PROMPT_VERSION),
    )
    with pytest.raises(DeciderClientError) as raised:
        decider.ask(request)
    return raised.value


def test_replay_mismatch_on_model(tmp_path: Path) -> None:
    store, run_id = _stored(tmp_path, _request())
    error = _ask(store, run_id, _request(model="other-model"))
    assert str(error) == MISMATCH_REASON
    assert error.retryable is False
    store.close()


def test_replay_mismatch_on_prompt_version(tmp_path: Path) -> None:
    store, run_id = _stored(tmp_path, _request())
    error = _ask(store, run_id, _request(), prompt_version="v-other")
    assert str(error) == MISMATCH_REASON
    store.close()


def test_replay_mismatch_on_state(tmp_path: Path) -> None:
    store, run_id = _stored(tmp_path, _request())
    error = _ask(store, run_id, _request(state={"goal": "another"}))
    assert str(error) == MISMATCH_REASON
    store.close()


def test_replay_mismatch_on_questions(tmp_path: Path) -> None:
    store, run_id = _stored(tmp_path, _request())
    changed = {
        "operation": {
            "type": "choice",
            "criteria": {"click": "c", "done": "another"},
        }
    }
    error = _ask(store, run_id, _request(questions=changed))
    assert str(error) == MISMATCH_REASON
    store.close()


def test_replay_missing_call(tmp_path: Path) -> None:
    decider = ReplayDecider(ReplayCursor([]), prompt_version=PROMPT_VERSION)
    with pytest.raises(DeciderClientError) as raised:
        decider.ask(_request())
    assert str(raised.value) == MISSING_REASON
    assert raised.value.retryable is False


def test_replay_unused_call_reported(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    first = _request()
    first_dict = first.model_dump(mode="json")
    from menu_browse.store.trace import RecordedCall

    for request_dict in (first_dict, _request(state={"goal": "other"}).model_dump(mode="json")):
        call = RecordedCall(
            seq=0,
            kind="decider",
            model=MODEL,
            prompt_version=PROMPT_VERSION,
            request=request_dict,
            reply=_response().model_dump(mode="json"),
            status=None,
            seconds=0.1,
            input_tokens=10,
            output_tokens=2,
            error=None,
            retryable=None,
        )
        store.record_call(run_id, call)
    cursor = ReplayCursor(store.calls(run_id))
    decider = ReplayDecider(cursor, prompt_version=PROMPT_VERSION)

    assert decider.ask(first) == _response()
    assert cursor.unused() == 1
    store.close()


def test_replay_identical_requests_served_in_order(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    request = _request()
    request_dict = request.model_dump(mode="json")
    from menu_browse.store.trace import RecordedCall

    for choice in ("done", "click"):
        reply = DecisionResponse(
            model="pplx-decider-v1.3",
            answers={
                "operation": ChoiceAnswer(
                    type="choice",
                    choice=choice,
                    confidence=1.0,
                    probabilities={
                        "click": 1.0 if choice == "click" else 0.0,
                        "done": 1.0 if choice == "done" else 0.0,
                    },
                )
            },
            usage=Usage(input_tokens=10, output_tokens=2),
        ).model_dump(mode="json")
        call = RecordedCall(
            seq=0,
            kind="decider",
            model=MODEL,
            prompt_version=PROMPT_VERSION,
            request=request_dict,
            reply=reply,
            status=None,
            seconds=0.1,
            input_tokens=10,
            output_tokens=2,
            error=None,
            retryable=None,
        )
        store.record_call(run_id, call)
    cursor = ReplayCursor(store.calls(run_id))
    decider = ReplayDecider(cursor, prompt_version=PROMPT_VERSION)

    first = decider.ask(request)
    second = decider.ask(request)

    assert first.answers["operation"].choice == "done"
    assert second.answers["operation"].choice == "click"
    assert cursor.unused() == 0
    store.close()


def test_live_request_carries_no_fixture_path(page, tmp_path) -> None:
    from tests import test_live_hotel

    fixture_path = (
        Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "hotel_page.html"
    )
    factory, _ = test_live_hotel._scripted_factory(
        test_live_hotel.FULL_SCRIPT
    )
    path = tmp_path / "trace.sqlite"
    store = TraceStore(path)
    try:
        live = test_live_hotel.live_hotel
        code = live.run_live(
            page,
            "test-key-123",
            inner_factory=factory,
            stream=io.StringIO(),
            sleep=lambda _: None,
            db_path=path,
        )
        assert code == 0
        calls = store.calls(store.latest_record_run())
    finally:
        store.close()
    decider_calls = [call for call in calls if call.kind == "decider"]
    assert len(decider_calls) == 6
    for call in decider_calls:
        assert call.request["state"]["url"].startswith(live.HOTEL_URL)
    dumped = json.dumps([call.request for call in calls])
    assert str(fixture_path.resolve()) not in dumped
    assert fixture_path.resolve().as_posix() not in dumped
