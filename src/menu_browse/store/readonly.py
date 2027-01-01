"""Read-only SQLite access for the offline inspector.

Connections use a ``mode=ro`` URI. Nothing here creates, migrates or writes
the database file.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class MissingDatabaseError(Exception):
    """The trace database file does not exist."""


class TraceReadError(Exception):
    """The database cannot be read as a trace."""


class RunNotFoundError(TraceReadError):
    """The requested run id is not stored in the trace."""


def open_readonly(path: Path) -> sqlite3.Connection:
    db_path = Path(path)
    if not db_path.is_file():
        raise MissingDatabaseError(f"trace database not found: {db_path}")
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise TraceReadError(f"cannot open trace database: {exc}") from exc
    conn.row_factory = sqlite3.Row
    return conn


def _tables(conn: sqlite3.Connection) -> set[str]:
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    except sqlite3.Error as exc:
        raise TraceReadError(f"cannot read trace database: {exc}") from exc
    return {str(row["name"]) for row in rows}


def _require_runs(tables: set[str]) -> None:
    if "runs" not in tables:
        raise TraceReadError("trace database has no runs table")


def _loads(text: str | None) -> Any:
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise TraceReadError(f"stored JSON is invalid: {exc}") from exc


def latest_run_id(conn: sqlite3.Connection) -> int:
    _require_runs(_tables(conn))
    row = conn.execute("SELECT MAX(run_id) AS run_id FROM runs").fetchone()
    if row["run_id"] is None:
        raise TraceReadError("trace database has no runs")
    return int(row["run_id"])


def read_run(conn: sqlite3.Connection, run_id: int) -> dict[str, Any]:
    _require_runs(_tables(conn))
    row = conn.execute(
        "SELECT run_id, created_at, mode, replay_of, result_state, result_steps,"
        " result_reason, verifier_passed, verifier_failures"
        " FROM runs WHERE run_id = ?",
        (run_id,),
    ).fetchone()
    if row is None:
        raise RunNotFoundError(f"no run with id {run_id}")
    passed = row["verifier_passed"]
    return {
        "run_id": row["run_id"],
        "created_at": row["created_at"],
        "mode": row["mode"],
        "replay_of": row["replay_of"],
        "result_state": row["result_state"],
        "result_steps": row["result_steps"],
        "result_reason": row["result_reason"],
        "verifier_passed": None if passed is None else bool(passed),
        "verifier_failures": _loads(row["verifier_failures"]),
    }


def read_calls(conn: sqlite3.Connection, run_id: int) -> list[dict[str, Any]]:
    tables = _tables(conn)
    _require_runs(tables)
    if "calls" not in tables:
        return []
    rows = conn.execute(
        "SELECT seq, kind, model, prompt_version, request, reply, status,"
        " seconds, input_tokens, output_tokens, error, retryable"
        " FROM calls WHERE run_id = ? ORDER BY seq",
        (run_id,),
    ).fetchall()
    calls: list[dict[str, Any]] = []
    for row in rows:
        envelope = _loads(row["request"])
        request = (
            envelope.get("request", envelope)
            if isinstance(envelope, dict)
            else envelope
        )
        retryable = row["retryable"]
        calls.append(
            {
                "seq": row["seq"],
                "kind": row["kind"],
                "model": row["model"],
                "prompt_version": row["prompt_version"],
                "request": request,
                "reply": _loads(row["reply"]),
                "status": row["status"],
                "seconds": row["seconds"],
                "input_tokens": row["input_tokens"],
                "output_tokens": row["output_tokens"],
                "error": row["error"],
                "retryable": None if retryable is None else bool(retryable),
            }
        )
    return calls


def read_events(conn: sqlite3.Connection, run_id: int) -> list[dict[str, Any]]:
    tables = _tables(conn)
    _require_runs(tables)
    if "events" not in tables:
        return []
    rows = conn.execute(
        "SELECT seq, step, kind, data FROM events"
        " WHERE run_id = ? ORDER BY seq",
        (run_id,),
    ).fetchall()
    return [
        {
            "seq": row["seq"],
            "step": row["step"],
            "kind": row["kind"],
            "data": _loads(row["data"]),
        }
        for row in rows
    ]
