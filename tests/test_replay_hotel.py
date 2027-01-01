"""Offline tests for the hotel trace replay script."""

from __future__ import annotations

import importlib.util
import io
import json
import sqlite3
import sys
from pathlib import Path

from menu_browse.store.replay import MISMATCH_REASON, MISSING_REASON, UNUSED_REASON
from menu_browse.store.trace import TraceStore
from menu_browse.verify.hotel import Verdict
from tests import test_live_hotel

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "replay_hotel.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("replay_hotel", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


replay_hotel = _load_script()
live_hotel = test_live_hotel.live_hotel


def _record(page, db_path: Path) -> int:
    factory, _ = test_live_hotel._scripted_factory(test_live_hotel.FULL_SCRIPT)
    code = live_hotel.run_live(
        page,
        "test-key-123",
        inner_factory=factory,
        stream=io.StringIO(),
        sleep=lambda _: None,
        db_path=db_path,
    )
    assert code == 0
    store = TraceStore(db_path)
    try:
        return store.latest_record_run()
    finally:
        store.close()


def _replay(page, db_path: Path):
    store = TraceStore(db_path)
    try:
        record_run_id = store.latest_record_run()
        output = io.StringIO()
        code = replay_hotel.run_replay(
            page, store, record_run_id, stream=output, sleep=lambda _: None
        )
        runs = []
        connection = sqlite3.connect(db_path)
        try:
            runs = list(
                connection.execute(
                    "SELECT run_id, mode, replay_of, result_state, result_steps, "
                    "result_reason, verifier_passed FROM runs ORDER BY run_id"
                )
            )
        finally:
            connection.close()
        return code, output.getvalue(), runs
    finally:
        store.close()


def test_replay_passes_offline_without_key(page, tmp_path, monkeypatch) -> None:
    db_path = tmp_path / "trace.sqlite"
    _record(page, db_path)
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)

    code, output, runs = _replay(page, db_path)

    assert code == 0
    assert "verifier: passed=True failures=[]" in output
    assert "recorded verifier (comparison only): passed=True" in output
    assert runs[-1][1] == "replay"
    assert runs[-1][2] == 1
    assert runs[-1][3] == "done"
    assert runs[-1][4] == 6
    assert runs[-1][6] == 1


def test_replay_uses_own_verdict(page, tmp_path, monkeypatch) -> None:
    db_path = tmp_path / "trace.sqlite"
    _record(page, db_path)
    monkeypatch.setattr(
        replay_hotel,
        "verify_hotel",
        lambda *args, **kwargs: Verdict(passed=False, failures=["broken"]),
    )

    code, output, runs = _replay(page, db_path)

    assert code == 1
    assert "verifier: passed=False failures=['broken']" in output
    assert "recorded verifier (comparison only): passed=True" in output
    assert runs[-1][1] == "replay"
    assert runs[-1][6] == 0


def test_replay_passes_helper_cap(page, tmp_path, monkeypatch) -> None:
    db_path = tmp_path / "trace.sqlite"
    _record(page, db_path)
    seen: dict[str, object] = {}
    real_run = replay_hotel.run

    def spy(*args, **kwargs):
        seen.update(kwargs)
        return real_run(*args, **kwargs)

    monkeypatch.setattr(replay_hotel, "run", spy)

    code, _, _ = _replay(page, db_path)

    assert code == 0
    assert seen["max_field_text_calls"] == live_hotel.MAX_FIELD_TEXT_CALLS


def test_replay_mismatch_exits_nonzero(page, tmp_path) -> None:
    db_path = tmp_path / "trace.sqlite"
    record_run_id = _record(page, db_path)
    connection = sqlite3.connect(db_path)
    try:
        row = connection.execute(
            "SELECT call_id, request FROM calls WHERE run_id = ? AND seq = 1",
            (record_run_id,),
        ).fetchone()
        envelope = json.loads(row[1])
        envelope["request"]["state"]["title"] = "tampered title"
        connection.execute(
            "UPDATE calls SET request = ? WHERE call_id = ?",
            (
                json.dumps(
                    envelope,
                    sort_keys=True,
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                row[0],
            ),
        )
        connection.commit()
    finally:
        connection.close()

    code, output, runs = _replay(page, db_path)

    assert code == 1
    assert f"reason={MISMATCH_REASON}" in output
    assert runs[-1][3] == "error"
    assert runs[-1][4] == 1


def test_replay_unused_call_exits_nonzero(page, tmp_path) -> None:
    db_path = tmp_path / "trace.sqlite"
    record_run_id = _record(page, db_path)
    connection = sqlite3.connect(db_path)
    try:
        extra = json.dumps(
            {
                "kind": "decider",
                "model": None,
                "prompt_version": None,
                "request": {"state": {"goal": "unused"}},
            },
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        connection.execute(
            "INSERT INTO calls (run_id, seq, kind, request, seconds) "
            "VALUES (?, ?, 'decider', ?, 0.0)",
            (record_run_id, 8, extra),
        )
        connection.commit()
    finally:
        connection.close()

    code, output, runs = _replay(page, db_path)

    assert code == 1
    assert f"replay error: {UNUSED_REASON} (1 left)" in output
    assert runs[-1][3] == "error"
    assert runs[-1][5] == UNUSED_REASON
    assert runs[-1][6] == 1


def test_replay_missing_call_exits_nonzero(page, tmp_path) -> None:
    db_path = tmp_path / "trace.sqlite"
    record_run_id = _record(page, db_path)
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            "DELETE FROM calls WHERE run_id = ? AND seq = "
            "(SELECT MAX(seq) FROM calls WHERE run_id = ?)",
            (record_run_id, record_run_id),
        )
        connection.commit()
    finally:
        connection.close()

    code, _, runs = _replay(page, db_path)

    assert code == 1
    assert runs[-1][3] == "error"
    assert runs[-1][5] == MISSING_REASON
    assert runs[-1][6] == 1


def test_replay_needs_no_key_or_env(tmp_path, monkeypatch, capsys) -> None:
    db_path = tmp_path / "trace.sqlite"
    store = TraceStore(db_path)
    run_id = store.start_run("record")
    store.finish_run(
        run_id, state="done", steps=1, reason="unused", passed=True, failures=[]
    )
    store.close()
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    real_open = open

    def guarded_open(path, *args, **kwargs):
        if ".env" in str(path):
            raise AssertionError(".env read")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", guarded_open)

    class FakeBrowser:
        def new_context(self):
            return self

        def new_page(self):
            return object()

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

    monkeypatch.setattr(replay_hotel, "sync_playwright", FakePlaywright)
    monkeypatch.setattr(replay_hotel, "run_replay", lambda *args, **kwargs: 0)

    assert replay_hotel.main(["--db", str(db_path)]) == 0
    assert replay_hotel.main(["--db", str(tmp_path / "missing.sqlite")]) == 2
    capsys.readouterr()

    empty_path = tmp_path / "empty.sqlite"
    TraceStore(empty_path).close()
    assert replay_hotel.main(["--db", str(empty_path)]) == 2
    assert "nothing to replay" in capsys.readouterr().out
