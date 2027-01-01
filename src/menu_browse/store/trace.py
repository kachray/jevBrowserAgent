"""SQLite trace store: runs, provider calls, results and verifier verdicts."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from menu_browse.store.replay import canonical_key

DEFAULT_TRACE_PATH = Path("traces") / "live_hotel.sqlite"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  run_id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  mode TEXT NOT NULL CHECK (mode IN ('record', 'replay')),
  replay_of INTEGER REFERENCES runs(run_id),
  result_state TEXT,
  result_steps INTEGER,
  result_reason TEXT,
  verifier_passed INTEGER,
  verifier_failures TEXT
);
CREATE TABLE IF NOT EXISTS calls (
  call_id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER NOT NULL REFERENCES runs(run_id),
  seq INTEGER NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('decider', 'field_text')),
  model TEXT,
  prompt_version TEXT,
  request TEXT NOT NULL,
  reply TEXT,
  status INTEGER,
  seconds REAL NOT NULL,
  input_tokens INTEGER,
  output_tokens INTEGER,
  error TEXT,
  retryable INTEGER,
  UNIQUE (run_id, seq)
);
CREATE TABLE IF NOT EXISTS events (
  event_id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER NOT NULL REFERENCES runs(run_id),
  seq INTEGER NOT NULL,
  step INTEGER NOT NULL,
  kind TEXT NOT NULL,
  data TEXT NOT NULL,
  UNIQUE (run_id, seq)
);
"""

EVENT_KINDS = ("observe", "choose", "field_text", "act")


def _strict() -> ConfigDict:
    return ConfigDict(strict=True, extra="forbid")


class RecordedCall(BaseModel):
    model_config = _strict()

    seq: int
    kind: Literal["decider", "field_text"]
    model: str | None
    prompt_version: str | None
    request: dict[str, Any]
    reply: dict[str, Any] | None
    status: int | None
    seconds: float
    input_tokens: int | None
    output_tokens: int | None
    error: str | None
    retryable: bool | None


class RecordedEvent(BaseModel):
    model_config = _strict()

    seq: int
    step: int
    kind: Literal["observe", "choose", "field_text", "act"]
    data: dict[str, Any]


class RunRecord(BaseModel):
    model_config = _strict()

    run_id: int
    mode: Literal["record", "replay"]
    replay_of: int | None
    result_state: str | None
    result_steps: int | None
    result_reason: str | None
    verifier_passed: bool | None
    verifier_failures: list[str] | None


class TraceStore:
    """One SQLite file holding recorded runs and their provider calls."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def start_run(self, mode: str, *, replay_of: int | None = None) -> int:
        if mode not in ("record", "replay"):
            raise ValueError(f"unknown run mode: {mode}")
        cursor = self._conn.execute(
            "INSERT INTO runs (created_at, mode, replay_of) VALUES (?, ?, ?)",
            (datetime.now(UTC).isoformat(), mode, replay_of),
        )
        self._conn.commit()
        return int(cursor.lastrowid)

    def record_call(self, run_id: int, call: RecordedCall) -> None:
        # seq is assigned here so decider and helper wrappers share one order.
        next_seq = self._conn.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM calls WHERE run_id = ?", (run_id,)
        ).fetchone()[0]
        request_json = canonical_key(
            call.kind,
            call.model,
            call.prompt_version,
            call.request,
        )
        reply = call.reply
        reply_json = (
            None
            if reply is None
            else json.dumps(
                reply, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            )
        )
        self._conn.execute(
            "INSERT INTO calls (run_id, seq, kind, model, prompt_version, request,"
            " reply, status, seconds, input_tokens, output_tokens, error, retryable)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                run_id,
                next_seq,
                call.kind,
                call.model,
                call.prompt_version,
                request_json,
                reply_json,
                call.status,
                call.seconds,
                call.input_tokens,
                call.output_tokens,
                call.error,
                None if call.retryable is None else int(call.retryable),
            ),
        )
        self._conn.commit()

    def record_event(self, run_id: int, event: Any) -> None:
        # Any object with step, kind and data is accepted; kind is checked here.
        if event.kind not in EVENT_KINDS:
            raise ValueError(f"unknown event kind: {event.kind}")
        next_seq = self._conn.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM events WHERE run_id = ?",
            (run_id,),
        ).fetchone()[0]
        data_json = json.dumps(
            event.data, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        self._conn.execute(
            "INSERT INTO events (run_id, seq, step, kind, data)"
            " VALUES (?, ?, ?, ?, ?)",
            (run_id, next_seq, event.step, event.kind, data_json),
        )
        self._conn.commit()

    def finish_run(
        self,
        run_id: int,
        *,
        state: str,
        steps: int,
        reason: str,
        passed: bool,
        failures: Sequence[str],
    ) -> None:
        if state not in ("done", "blocked", "error"):
            raise ValueError(f"unknown result state: {state}")
        cursor = self._conn.execute(
            "UPDATE runs SET result_state = ?, result_steps = ?, result_reason = ?,"
            " verifier_passed = ?, verifier_failures = ? WHERE run_id = ?",
            (
                state,
                steps,
                reason,
                int(passed),
                json.dumps(list(failures), ensure_ascii=False),
                run_id,
            ),
        )
        if cursor.rowcount == 0:
            raise LookupError(f"no run with id {run_id}")
        self._conn.commit()

    def calls(self, run_id: int) -> list[RecordedCall]:
        rows = self._conn.execute(
            "SELECT seq, kind, model, prompt_version, request, reply, status,"
            " seconds, input_tokens, output_tokens, error, retryable"
            " FROM calls WHERE run_id = ? ORDER BY seq",
            (run_id,),
        ).fetchall()
        calls: list[RecordedCall] = []
        for row in rows:
            envelope = json.loads(row["request"])
            reply = None if row["reply"] is None else json.loads(row["reply"])
            retryable = None if row["retryable"] is None else bool(row["retryable"])
            calls.append(
                RecordedCall(
                    seq=row["seq"],
                    kind=row["kind"],
                    model=row["model"],
                    prompt_version=row["prompt_version"],
                    request=envelope["request"],
                    reply=reply,
                    status=row["status"],
                    seconds=float(row["seconds"]),
                    input_tokens=row["input_tokens"],
                    output_tokens=row["output_tokens"],
                    error=row["error"],
                    retryable=retryable,
                )
            )
        return calls

    def events(self, run_id: int) -> list[RecordedEvent]:
        rows = self._conn.execute(
            "SELECT seq, step, kind, data FROM events"
            " WHERE run_id = ? ORDER BY seq",
            (run_id,),
        ).fetchall()
        return [
            RecordedEvent(
                seq=row["seq"],
                step=row["step"],
                kind=row["kind"],
                data=json.loads(row["data"]),
            )
            for row in rows
        ]

    def run(self, run_id: int) -> RunRecord:
        row = self._conn.execute(
            "SELECT run_id, mode, replay_of, result_state, result_steps,"
            " result_reason, verifier_passed, verifier_failures"
            " FROM runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        if row is None:
            raise LookupError(f"no run with id {run_id}")
        failures = (
            None
            if row["verifier_failures"] is None
            else json.loads(row["verifier_failures"])
        )
        return RunRecord(
            run_id=row["run_id"],
            mode=row["mode"],
            replay_of=row["replay_of"],
            result_state=row["result_state"],
            result_steps=row["result_steps"],
            result_reason=row["result_reason"],
            verifier_passed=(
                None if row["verifier_passed"] is None else bool(row["verifier_passed"])
            ),
            verifier_failures=failures,
        )

    def latest_record_run(self) -> int:
        row = self._conn.execute(
            "SELECT MAX(run_id) AS run_id FROM runs"
            " WHERE mode = 'record' AND result_state IS NOT NULL"
        ).fetchone()
        if row["run_id"] is None:
            raise LookupError("no recorded run in this trace")
        return int(row["run_id"])

    def close(self) -> None:
        self._conn.close()
