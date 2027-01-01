"""Tests for the SQLite trace store."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from menu_browse.store.trace import (
    RecordedCall,
    RecordedEvent,
    RunRecord,
    TraceStore,
)


def _call(seq: int = 0, kind: str = "decider") -> RecordedCall:
    return RecordedCall(
        seq=seq,
        kind=kind,
        model="model-x",
        prompt_version="v1",
        request={"model": "model-x"},
        reply={"ok": True},
        status=None,
        seconds=1.5,
        input_tokens=10,
        output_tokens=2,
        error=None,
        retryable=None,
    )


class _Event:
    def __init__(self, step: int, kind: str, data: dict) -> None:
        self.step = step
        self.kind = kind
        self.data = data


def test_schema_creates_runs_calls_and_events(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "trace.sqlite"
    TraceStore(path).close()

    conn = sqlite3.connect(path)
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"runs", "calls", "events"} <= tables
        runs_cols = [row[1] for row in conn.execute("PRAGMA table_info(runs)")]
        calls_cols = [row[1] for row in conn.execute("PRAGMA table_info(calls)")]
        events_cols = [row[1] for row in conn.execute("PRAGMA table_info(events)")]
        events_fks = [
            (row[2], row[3], row[4])
            for row in conn.execute("PRAGMA foreign_key_list(events)")
        ]
    finally:
        conn.close()
    assert events_cols == ["event_id", "run_id", "seq", "step", "kind", "data"]
    assert events_fks == [("runs", "run_id", "run_id")]
    assert runs_cols == [
        "run_id",
        "created_at",
        "mode",
        "replay_of",
        "result_state",
        "result_steps",
        "result_reason",
        "verifier_passed",
        "verifier_failures",
    ]
    assert calls_cols == [
        "call_id",
        "run_id",
        "seq",
        "kind",
        "model",
        "prompt_version",
        "request",
        "reply",
        "status",
        "seconds",
        "input_tokens",
        "output_tokens",
        "error",
        "retryable",
    ]


def test_record_and_read_calls_in_order(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    first = _call(kind="decider")
    store.record_call(run_id, first)
    second = _call(kind="field_text").model_copy(
        update={
            "model": None,
            "prompt_version": None,
            "request": {"goal": "g", "label": "City"},
            "reply": {"text": None},
            "status": 429,
            "input_tokens": None,
            "output_tokens": None,
            "error": "boom",
            "retryable": False,
        }
    )
    store.record_call(run_id, second)

    calls = store.calls(run_id)

    assert [call.seq for call in calls] == [1, 2]
    assert calls[0] == first.model_copy(update={"seq": 1})
    assert calls[1] == second.model_copy(update={"seq": 2})
    store.close()


def test_finish_run_stores_result_and_verdict(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    store.finish_run(
        run_id,
        state="done",
        steps=6,
        reason="the source suggested done",
        passed=True,
        failures=[],
    )

    assert store.run(run_id) == RunRecord(
        run_id=run_id,
        mode="record",
        replay_of=None,
        result_state="done",
        result_steps=6,
        result_reason="the source suggested done",
        verifier_passed=True,
        verifier_failures=[],
    )
    store.close()


def test_latest_record_run_ignores_replay_rows(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    with pytest.raises(LookupError):
        store.latest_record_run()
    record_id = store.start_run("record")
    store.finish_run(
        record_id, state="done", steps=1, reason="done", passed=True, failures=[]
    )
    store.start_run("replay", replay_of=record_id)

    assert store.latest_record_run() == record_id
    store.close()


def test_latest_record_run_ignores_unfinished_runs(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    store.start_run("record")
    with pytest.raises(LookupError):
        store.latest_record_run()

    finished_id = store.start_run("record")
    store.finish_run(
        finished_id, state="done", steps=1, reason="done", passed=True, failures=[]
    )
    store.start_run("record")

    assert store.latest_record_run() == finished_id
    store.close()


def test_old_database_without_events_gets_empty_table(tmp_path: Path) -> None:
    path = tmp_path / "old.sqlite"
    store = TraceStore(path)
    run_id = store.start_run("record")
    store.finish_run(
        run_id, state="done", steps=1, reason="done", passed=True, failures=[]
    )
    store.close()
    conn = sqlite3.connect(path)
    try:
        conn.execute("DROP TABLE events")
        conn.commit()
    finally:
        conn.close()

    reopened = TraceStore(path)
    try:
        assert reopened.events(run_id) == []
        assert reopened.run(run_id).result_state == "done"
    finally:
        reopened.close()


def test_record_and_read_events_in_order(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    store.record_event(
        run_id, _Event(step=1, kind="observe", data={"control_count": 0})
    )
    store.record_event(
        run_id,
        _Event(step=1, kind="choose", data={"outcome": "chosen", "kind": "done"}),
    )

    events = store.events(run_id)

    assert events == [
        RecordedEvent(seq=1, step=1, kind="observe", data={"control_count": 0}),
        RecordedEvent(
            seq=2, step=1, kind="choose", data={"outcome": "chosen", "kind": "done"}
        ),
    ]
    store.close()


def test_events_are_numbered_per_run(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    first = store.start_run("record")
    second = store.start_run("record")
    store.record_event(first, _Event(step=1, kind="observe", data={}))
    store.record_event(second, _Event(step=1, kind="observe", data={}))

    assert [event.seq for event in store.events(first)] == [1]
    assert [event.seq for event in store.events(second)] == [1]
    store.close()


def test_record_event_rejects_unknown_kind(tmp_path: Path) -> None:
    store = TraceStore(tmp_path / "trace.sqlite")
    run_id = store.start_run("record")
    with pytest.raises(ValueError):
        store.record_event(run_id, _Event(step=1, kind="terminal", data={}))
    assert store.events(run_id) == []
    store.close()


def test_traces_folder_is_gitignored() -> None:
    gitignore = Path(__file__).resolve().parents[1] / ".gitignore"
    lines = [line.strip() for line in gitignore.read_text().splitlines()]
    assert "traces/" in lines
