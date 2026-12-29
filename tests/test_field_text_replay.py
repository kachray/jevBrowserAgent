"""Tests for recording and replaying the text helper."""

from __future__ import annotations

from pathlib import Path

import pytest

from menu_browse.agent.decider_source import MODEL, PROMPT_VERSION
from menu_browse.decider.contract import (
    ChoiceAnswer,
    DecisionRequest,
    DecisionResponse,
    Usage,
)
from menu_browse.decider.record import RecordingDecider
from menu_browse.llm.fake import FakeFieldText
from menu_browse.llm.field_text import FieldTextError
from menu_browse.llm.record import RecordingFieldText
from menu_browse.llm.replay import ReplayFieldText
from menu_browse.store.replay import MISMATCH_REASON, MISSING_REASON, ReplayCursor
from menu_browse.store.trace import TraceStore


def _record(store: TraceStore, inner) -> int:
    run_id = store.start_run("record")
    try:
        RecordingFieldText(
            inner, store, run_id, model=None, prompt_version=None
        ).write("find a hotel", "City")
    except FieldTextError:
        pass
    return run_id


def test_record_and_replay_text(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = _record(store, FakeFieldText(["Lisbon"]))

    replay = ReplayFieldText(
        ReplayCursor(store.calls(run_id)), model=None, prompt_version=None
    )
    assert replay.write("find a hotel", "City") == "Lisbon"
    assert len(store.calls(run_id)) == 1
    store.close()


def test_record_and_replay_none(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = _record(store, FakeFieldText([None]))

    replay = ReplayFieldText(
        ReplayCursor(store.calls(run_id)), model=None, prompt_version=None
    )
    assert replay.write("find a hotel", "City") is None
    store.close()


def test_replay_helper_error(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    inner = FakeFieldText([FieldTextError("helper down")])
    run_id = _record(store, inner)

    replay = ReplayFieldText(
        ReplayCursor(store.calls(run_id)), model=None, prompt_version=None
    )
    with pytest.raises(FieldTextError, match="^helper down$"):
        replay.write("find a hotel", "City")
    store.close()


def test_helper_mismatch_on_label(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = _record(store, FakeFieldText(["Lisbon"]))

    replay = ReplayFieldText(
        ReplayCursor(store.calls(run_id)), model=None, prompt_version=None
    )
    with pytest.raises(FieldTextError) as raised:
        replay.write("find a hotel", "Town")
    assert str(raised.value) == MISMATCH_REASON
    store.close()


class _FakeDecider:
    def ask(self, request: DecisionRequest) -> DecisionResponse:
        return DecisionResponse(
            model="m",
            answers={
                "operation": ChoiceAnswer(
                    type="choice",
                    choice="done",
                    confidence=1.0,
                    probabilities={"click": 0.0, "done": 1.0},
                )
            },
            usage=Usage(input_tokens=1, output_tokens=1),
        )


def _decider_request() -> DecisionRequest:
    return DecisionRequest(
        model=MODEL,
        state={"goal": "g"},
        questions={
            "operation": {
                "type": "choice",
                "criteria": {"click": "c", "done": "d"},
            }
        },
    )


def test_cross_kind_order_enforced(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    RecordingDecider(
        _FakeDecider(), store, run_id, prompt_version=PROMPT_VERSION
    ).ask(_decider_request())

    replay = ReplayFieldText(
        ReplayCursor(store.calls(run_id)), model=None, prompt_version=None
    )
    with pytest.raises(FieldTextError) as raised:
        replay.write("find a hotel", "City")
    assert str(raised.value) == MISMATCH_REASON
    store.close()


def test_missing_helper_call(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")

    replay = ReplayFieldText(
        ReplayCursor(store.calls(run_id)), model=None, prompt_version=None
    )
    with pytest.raises(FieldTextError) as raised:
        replay.write("find a hotel", "City")
    assert str(raised.value) == MISSING_REASON
    store.close()
