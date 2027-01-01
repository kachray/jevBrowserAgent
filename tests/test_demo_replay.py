"""Offline tests for the committed synthetic hotel demo recording."""

from __future__ import annotations

import importlib.util
import io
import json
import shutil
import sqlite3
import sys
from pathlib import Path

from menu_browse.agent.decider_source import MODEL, PROMPT_VERSION

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_DB = REPO_ROOT / "demo" / "hotel.sqlite"
REPLAY_PATH = REPO_ROOT / "scripts" / "replay_hotel.py"
RECORD_PATH = REPO_ROOT / "scripts" / "record_demo.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


replay_hotel = _load("replay_hotel", REPLAY_PATH)
record_demo = _load("record_demo", RECORD_PATH)
live_hotel = record_demo.live_hotel


def _rows(db_path: Path):
    connection = sqlite3.connect(db_path)
    try:
        runs = list(
            connection.execute(
                "SELECT run_id, mode, replay_of, result_state, result_steps, "
                "result_reason, verifier_passed, verifier_failures "
                "FROM runs ORDER BY run_id"
            )
        )
        calls = list(
            connection.execute(
                "SELECT run_id, seq, kind, model, prompt_version, request, reply, "
                "status, input_tokens, output_tokens, error, retryable "
                "FROM calls ORDER BY call_id"
            )
        )
        return runs, calls
    finally:
        connection.close()


def _event_rows(db_path: Path):
    connection = sqlite3.connect(db_path)
    try:
        return list(
            connection.execute(
                "SELECT run_id, seq, step, kind, data FROM events ORDER BY seq"
            )
        )
    finally:
        connection.close()


def _guard_env(monkeypatch) -> None:
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    real_open = open

    def guarded_open(path, *args, **kwargs):
        if ".env" in str(path):
            raise AssertionError(".env read")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", guarded_open)


def test_committed_demo_replays_and_verifier_passes(page, tmp_path, monkeypatch) -> None:
    _guard_env(monkeypatch)
    db_path = tmp_path / "demo.sqlite"
    shutil.copyfile(DEMO_DB, db_path)
    store = replay_hotel.TraceStore(db_path)
    try:
        record_run_id = store.latest_record_run()
        output = io.StringIO()
        code = replay_hotel.run_replay(
            page, store, record_run_id, stream=output, sleep=lambda _: None
        )
    finally:
        store.close()

    assert code == 0
    assert "verifier: passed=True failures=[]" in output.getvalue()
    runs, _ = _rows(db_path)
    assert runs[-1][1] == "replay"
    assert runs[-1][2] == 1
    assert runs[-1][3] == "done"
    assert runs[-1][4] == 6
    assert runs[-1][6] == 1


def test_committed_demo_replays_from_another_checkout_location(
    page, tmp_path, monkeypatch
) -> None:
    _guard_env(monkeypatch)
    other = tmp_path / "other-checkout"
    db_path = other / "demo" / "hotel.sqlite"
    db_path.parent.mkdir(parents=True)
    shutil.copyfile(DEMO_DB, db_path)
    monkeypatch.chdir(other)

    store = replay_hotel.TraceStore(db_path)
    try:
        record_run_id = store.latest_record_run()
        output = io.StringIO()
        code = replay_hotel.run_replay(
            page, store, record_run_id, stream=output, sleep=lambda _: None
        )
    finally:
        store.close()

    assert code == 0
    assert "verifier: passed=True failures=[]" in output.getvalue()
    _, calls = _rows(DEMO_DB)
    roots = (str(REPO_ROOT), str(tmp_path))
    for call in calls:
        for text in call[5:7]:
            if text is None:
                continue
            for root in roots:
                assert root not in text


def test_committed_demo_file_is_left_unchanged(page, tmp_path, monkeypatch) -> None:
    _guard_env(monkeypatch)
    before = DEMO_DB.read_bytes()
    db_path = tmp_path / "demo.sqlite"
    shutil.copyfile(DEMO_DB, db_path)
    store = replay_hotel.TraceStore(db_path)
    try:
        record_run_id = store.latest_record_run()
        code = replay_hotel.run_replay(
            page,
            store,
            record_run_id,
            stream=io.StringIO(),
            sleep=lambda _: None,
        )
    finally:
        store.close()

    assert code == 0
    assert DEMO_DB.read_bytes() == before
    runs, calls = _rows(DEMO_DB)
    assert len(runs) == 1
    assert runs[0][1] == "record"
    assert len(calls) == 7
    assert len(_rows(db_path)[0]) == 2


def test_committed_demo_is_synthetic_and_self_consistent() -> None:
    runs, calls = _rows(DEMO_DB)
    assert len(runs) == 1
    assert runs[0][1] == "record"
    assert runs[0][3] == "done"
    assert runs[0][4] == 6
    assert runs[0][6] == 1
    assert runs[0][7] == "[]"

    decider_calls = [call for call in calls if call[2] == "decider"]
    text_calls = [call for call in calls if call[2] == "field_text"]
    assert len(decider_calls) == 6
    assert len(text_calls) == 1
    for call in decider_calls:
        assert call[3] == MODEL
        assert call[4] == PROMPT_VERSION
        assert call[8] == 0
        assert call[9] == 0
        request = json.loads(call[5])
        reply = json.loads(call[6])
        assert reply["model"] == request["request"]["model"]
        assert request["request"]["state"]["url"].startswith(live_hotel.HOTEL_URL)
    text = text_calls[0]
    assert text[3] is None
    assert text[4] is None
    assert json.loads(text[6]) == {"text": live_hotel.CITY}

    raw = DEMO_DB.read_bytes()
    for marker in (b"Authorization", b"Bearer", b"test-key", b".env"):
        assert marker not in raw


def test_committed_demo_has_events() -> None:
    events = _event_rows(DEMO_DB)
    run_id = _rows(DEMO_DB)[0][0][0]

    assert events
    assert {row[0] for row in events} == {run_id}
    assert [row[1] for row in events] == list(range(1, len(events) + 1))
    kinds = [row[3] for row in events]
    assert kinds[0] == "observe"
    assert "choose" in kinds
    assert "field_text" in kinds
    assert "act" in kinds
    assert "terminal" not in kinds
    for row in events:
        data = json.loads(row[4])
        assert "confidence" not in data
        assert "Lisbon" not in row[4]


def test_record_demo_regenerates_the_committed_recording(
    page, tmp_path, monkeypatch
) -> None:
    _guard_env(monkeypatch)
    db_path = tmp_path / "demo.sqlite"
    output = io.StringIO()
    code = record_demo.record_demo(page, db_path, stream=output)

    assert code == 0
    assert "verifier: passed=True failures=[]" in output.getvalue()
    committed_runs, committed_calls = _rows(DEMO_DB)
    new_runs, new_calls = _rows(db_path)
    assert [row[1:] for row in new_runs] == [row[1:] for row in committed_runs]
    assert [row[1:6] + row[7:] for row in new_calls] == [
        row[1:6] + row[7:] for row in committed_calls
    ]
    assert [row[1:] for row in _event_rows(db_path)] == [
        row[1:] for row in _event_rows(DEMO_DB)
    ]


def test_record_demo_twice_leaves_one_run(page, tmp_path, monkeypatch) -> None:
    _guard_env(monkeypatch)
    db_path = tmp_path / "demo.sqlite"
    first = record_demo.record_demo(page, db_path, stream=io.StringIO())
    second = record_demo.record_demo(page, db_path, stream=io.StringIO())

    assert first == 0
    assert second == 0
    runs, calls = _rows(db_path)
    assert len(runs) == 1
    assert len(calls) == 7
