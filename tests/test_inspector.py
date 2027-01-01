"""Offline tests for the read-only trace inspector."""

from __future__ import annotations

import builtins
import importlib.util
import io
import re
import sqlite3
import sys
from pathlib import Path

import pytest

from menu_browse.inspector.render import redact
from menu_browse.store.readonly import (
    MissingDatabaseError,
    TraceReadError,
    open_readonly,
    read_calls,
    read_events,
    read_run,
)
from menu_browse.store.trace import RecordedCall, TraceStore

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_DB = REPO_ROOT / "demo" / "hotel.sqlite"
INSPECT_PATH = REPO_ROOT / "scripts" / "inspect_run.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


inspect_run = _load("inspect_run", INSPECT_PATH)


class _Event:
    def __init__(self, step: int, kind: str, data: dict) -> None:
        self.step = step
        self.kind = kind
        self.data = data


def _call(
    *,
    request: dict | None = None,
    reply: dict | None = None,
    error: str | None = None,
    status: int | None = 200,
    seconds: float = 0.25,
    input_tokens: int | None = 12,
    output_tokens: int | None = 3,
    retryable: bool | None = None,
) -> RecordedCall:
    return RecordedCall(
        seq=0,
        kind="decider",
        model="perplexity-ai/pplx-decider-v1.3",
        prompt_version="menubrowse.decider-source.v4",
        request={"q": "x"} if request is None else request,
        reply={"ok": True} if reply is None else reply,
        status=status,
        seconds=seconds,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        error=error,
        retryable=retryable,
    )


def _make_db(
    path: Path,
    *,
    reason: str = "the source suggested done",
    failures: list[str] | None = None,
    events: list[_Event] | None = None,
    calls: list[RecordedCall] | None = None,
) -> int:
    store = TraceStore(path)
    try:
        run_id = store.start_run("record")
        for call in calls if calls is not None else [_call()]:
            store.record_call(run_id, call)
        for event in events if events is not None else []:
            store.record_event(run_id, event)
        store.finish_run(
            run_id,
            state="done",
            steps=1,
            reason=reason,
            passed=True,
            failures=failures if failures is not None else [],
        )
        return run_id
    finally:
        store.close()


def _inspect(db_path: Path, out_path: Path, *extra: str) -> int:
    return inspect_run.main(["--db", str(db_path), "--out", str(out_path), *extra])


def test_demo_page_shows_result_verdict_events_and_calls(tmp_path: Path) -> None:
    out = tmp_path / "inspector.html"
    code = inspect_run.main(["--db", str(DEMO_DB), "--out", str(out)])

    assert code == 0
    page = out.read_text(encoding="utf-8")
    assert "Offline inspector" in page
    assert "Loop state" in page
    assert "the source suggested done" in page
    assert "Verdict: <strong>passed</strong>" in page
    assert "<h3>Step 1</h3>" in page
    assert "<h3>Step 6</h3>" in page
    for kind in ("observe", "choose", "field_text", "act"):
        assert kind in page
    assert "perplexity-ai/pplx-decider-v1.3" in page
    assert "menubrowse.decider-source.v4" in page
    assert "Lisbon" in page
    assert "<details><summary>Request JSON</summary>" in page
    assert "<details><summary>Reply JSON</summary>" in page
    assert "No step events recorded for this run." not in page


def test_demo_bytes_unchanged(tmp_path: Path) -> None:
    before = DEMO_DB.read_bytes()
    out = tmp_path / "inspector.html"

    assert inspect_run.main(["--db", str(DEMO_DB), "--out", str(out)]) == 0
    assert DEMO_DB.read_bytes() == before


def test_empty_events_display_and_bytes_unchanged(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[])
    before = db.read_bytes()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    assert "No step events recorded for this run." in out.read_text(encoding="utf-8")
    assert db.read_bytes() == before


def test_missing_events_table_reads_as_empty_and_bytes_unchanged(
    tmp_path: Path,
) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[])
    conn = sqlite3.connect(db)
    try:
        conn.execute("DROP TABLE events")
        conn.commit()
    finally:
        conn.close()
    before = db.read_bytes()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    page = out.read_text(encoding="utf-8")
    assert "No step events recorded for this run." in page
    assert "perplexity-ai/pplx-decider-v1.3" in page
    assert db.read_bytes() == before


def test_missing_calls_table_reads_as_empty(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[])
    conn = sqlite3.connect(db)
    try:
        conn.execute("DROP TABLE calls")
        conn.commit()
    finally:
        conn.close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    assert "No calls recorded for this run." in out.read_text(encoding="utf-8")


def test_missing_database_is_not_created(tmp_path: Path) -> None:
    missing = tmp_path / "nested" / "missing.sqlite"
    out = tmp_path / "inspector.html"

    assert _inspect(missing, out) == 2
    assert not missing.exists()
    assert not missing.parent.exists()
    assert not out.exists()


def test_reader_refuses_missing_file_without_creating(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite"

    with pytest.raises(MissingDatabaseError):
        open_readonly(missing)
    assert not missing.exists()


def test_bad_out_writes_nothing(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[])
    out = tmp_path / "folder" / "inspector.txt"

    assert _inspect(db, out) == 2
    assert not out.exists()
    assert not out.parent.exists()


def test_run_selection_defaults_to_latest_and_respects_run_option(
    tmp_path: Path,
) -> None:
    db = tmp_path / "trace.sqlite"
    store = TraceStore(db)
    try:
        first = store.start_run("record")
        store.finish_run(
            first,
            state="done",
            steps=1,
            reason="first run reason",
            passed=True,
            failures=[],
        )
        second = store.start_run("record")
        store.finish_run(
            second,
            state="blocked",
            steps=2,
            reason="second run reason",
            passed=False,
            failures=["second failure"],
        )
    finally:
        store.close()

    out = tmp_path / "latest.html"
    assert inspect_run.main(["--db", str(db), "--out", str(out)]) == 0
    latest = out.read_text(encoding="utf-8")
    assert "second run reason" in latest
    assert "first run reason" not in latest
    assert "Verdict: <strong>failed</strong>" in latest
    assert "second failure" in latest

    out_first = tmp_path / "first.html"
    assert _inspect(db, out_first, "--run", str(first)) == 0
    selected = out_first.read_text(encoding="utf-8")
    assert "first run reason" in selected
    assert "second run reason" not in selected
    assert "Verdict: <strong>passed</strong>" in selected


def test_unknown_run_exits_one_and_writes_nothing(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[])
    out = tmp_path / "inspector.html"

    assert _inspect(db, out, "--run", "99") == 1
    assert not out.exists()


def test_database_with_empty_runs_table_exits_two(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    TraceStore(db).close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 2
    assert not out.exists()


def test_database_without_runs_table_is_an_error(tmp_path: Path) -> None:
    db = tmp_path / "other.sqlite"
    conn = sqlite3.connect(db)
    try:
        conn.execute("CREATE TABLE other (x INTEGER)")
        conn.commit()
    finally:
        conn.close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 2
    assert not out.exists()
    reader = open_readonly(db)
    try:
        with pytest.raises(TraceReadError):
            read_run(reader, 1)
        with pytest.raises(TraceReadError):
            read_calls(reader, 1)
        with pytest.raises(TraceReadError):
            read_events(reader, 1)
    finally:
        reader.close()


def test_inspector_works_when_trace_store_init_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[_Event(1, "observe", {"control_count": 1})])

    def explode(self, path):
        raise AssertionError("TraceStore must not be used")

    monkeypatch.setattr(TraceStore, "__init__", explode)
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    assert "observe" in out.read_text(encoding="utf-8")


def test_inspector_never_opens_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[])
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    real_open = builtins.open
    seen: list[str] = []

    def guarded_open(file, *args, **kwargs):
        seen.append(str(file))
        if ".env" in str(file):
            raise AssertionError(".env read")
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(io, "open", guarded_open)
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    assert not any(".env" in path for path in seen)


def test_page_has_csp_first_in_head_and_no_scripts(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    _make_db(db, events=[_Event(1, "observe", {"control_count": 1})])
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    page = out.read_text(encoding="utf-8")
    assert page.startswith("<!doctype html>")
    assert re.search(
        r"<head>\s*<meta http-equiv=\"Content-Security-Policy\" "
        r"content=\"default-src 'none'; style-src 'unsafe-inline'\">",
        page,
    )
    lower = page.lower()
    assert "<script" not in lower
    assert "<link" not in lower
    assert "<img" not in lower
    assert " src=" not in lower
    assert "javascript:" not in lower


def test_hostile_html_is_escaped_in_every_stored_field(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    store = TraceStore(db)
    try:
        run_id = store.start_run("record")
        store.record_call(
            run_id,
            _call(
                request={"prompt": '<b onmouseover="req()">request</b>'},
                reply={"text": "<svg onload=reply()></svg>"},
                error="<script>error()</script>",
            ),
        )
        store.record_event(
            run_id, _Event(1, "observe", {"note": "<script>event()</script>"})
        )
        store.finish_run(
            run_id,
            state="done",
            steps=1,
            reason='<script>alert("reason")</script>',
            passed=False,
            failures=['<img src=x onerror="fail()">'],
        )
    finally:
        store.close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    page = out.read_text(encoding="utf-8")
    lower = page.lower()
    assert "<script" not in lower
    assert "<img" not in lower
    assert "<svg" not in lower
    assert "<b onmouseover" not in page
    assert "&lt;script&gt;alert(&quot;reason&quot;)&lt;/script&gt;" in page
    assert "&lt;img src=x onerror=&quot;fail()&quot;&gt;" in page
    assert "&lt;script&gt;event()&lt;/script&gt;" in page
    assert "&lt;b onmouseover=" in page
    assert "&lt;svg onload=reply()&gt;&lt;/svg&gt;" in page
    assert "&lt;script&gt;error()&lt;/script&gt;" in page


def test_emails_and_phones_are_redacted(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    email = "alice.smith+test@example.com"
    phone = "+1 555 123 4567"
    local_phone = "555-123-4567"
    store = TraceStore(db)
    try:
        run_id = store.start_run("record")
        store.record_call(
            run_id,
            _call(
                request={"contact": f"mail {email} or call {phone}"},
                reply={"text": f"call {local_phone}"},
                error=f"failed for {email}",
            ),
        )
        store.record_event(
            run_id, _Event(1, "act", {"reason": f"reach {email} at {local_phone}"})
        )
        store.finish_run(
            run_id,
            state="done",
            steps=1,
            reason=f"wrote to {email}",
            passed=False,
            failures=[f"phone {phone} not allowed"],
        )
    finally:
        store.close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    page = out.read_text(encoding="utf-8")
    assert page.count("[redacted email]") >= 4
    assert page.count("[redacted phone]") >= 4
    for leaked in (
        email,
        "alice.smith",
        "555 123 4567",
        "555-123-4567",
        "5551234567",
        "+1 555",
    ):
        assert leaked not in page


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("mail alice@example.com now", "mail [redacted email] now"),
        ("call 555-123-4567", "call [redacted phone]"),
        ("call (555) 123-4567 today", "call [redacted phone] today"),
        ("id 1234567890", "id [redacted phone]"),
        ("intl +44 20 7946 0958", "intl [redacted phone]"),
        ("p=0.6666666666666666", "p=0.6666666666666666"),
        ("call 555.123.4567", "call [redacted phone]"),
        ("short 12345678", "short 12345678"),
        ("plus eight +12345678", "plus eight [redacted phone]"),
        ("glued a5551234567890b", "glued a5551234567890b"),
        ("date 2026-12-05", "date 2026-12-05"),
        ("stamp 2027-01-01 06:32:18", "stamp 2027-01-01 06:32:18"),
        ("sha256:aa12345678901234567890bb", "sha256:aa12345678901234567890bb"),
        (
            "https://example.com/2026-12-05/page",
            "https://example.com/2026-12-05/page",
        ),
        ("https://example.com/2027/01/01/news", "https://example.com/2027/01/01/news"),
    ],
)
def test_redact_rules(text: str, expected: str) -> None:
    assert redact(text) == expected


def test_numeric_values_and_decimal_strings_are_not_redacted(tmp_path: Path) -> None:
    db = tmp_path / "trace.sqlite"
    store = TraceStore(db)
    try:
        run_id = store.start_run("record")
        store.record_call(
            run_id,
            _call(
                request={"probabilities": {"a": 0.6666666666666666}},
                reply={
                    "probabilities": {"a": 0.6666666666666666, "b": 0.3333333333333333},
                    "confidence": 0.6666666666666666,
                    "count": 1234567890,
                    "note": "p=0.6666666666666666",
                },
            ),
        )
        store.finish_run(
            run_id, state="done", steps=1, reason="ok", passed=True, failures=[]
        )
    finally:
        store.close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    page = out.read_text(encoding="utf-8")
    assert "&quot;a&quot;: 0.6666666666666666" in page
    assert "&quot;b&quot;: 0.3333333333333333" in page
    assert "&quot;confidence&quot;: 0.6666666666666666" in page
    assert "&quot;count&quot;: 1234567890" in page
    assert "&quot;note&quot;: &quot;p=0.6666666666666666&quot;" in page
    assert "[redacted phone]" not in page


def test_timestamps_fingerprints_tokens_and_dated_urls_are_kept(
    tmp_path: Path,
) -> None:
    db = tmp_path / "trace.sqlite"
    created_at = "2027-01-01T06:32:18.935334+00:00"
    fingerprint = "sha256:aa12345678901234567890bb"
    url = "https://example.com/2027/01/01/news"
    dated = "https://example.com/2026-12-05/page"
    stamp = "2027-01-01 06:32:18"
    store = TraceStore(db)
    try:
        run_id = store.start_run("record")
        store.record_call(
            run_id,
            _call(
                request={"url": url, "seen_at": stamp},
                reply={"ok": True},
                input_tokens=1234567890,
                output_tokens=42,
            ),
        )
        store.record_event(
            run_id,
            _Event(
                1,
                "observe",
                {"fingerprint": fingerprint, "url": dated, "at": stamp},
            ),
        )
        store.finish_run(
            run_id, state="done", steps=1, reason="ok", passed=True, failures=[]
        )
    finally:
        store.close()
    conn = sqlite3.connect(db)
    try:
        conn.execute(
            "UPDATE runs SET created_at = ? WHERE run_id = ?", (created_at, run_id)
        )
        conn.commit()
    finally:
        conn.close()
    out = tmp_path / "inspector.html"

    assert _inspect(db, out) == 0
    page = out.read_text(encoding="utf-8")
    assert created_at in page
    assert fingerprint in page
    assert url in page
    assert dated in page
    assert stamp in page
    assert "<th>Input tokens</th><td>1234567890</td>" in page
    assert "<th>Output tokens</th><td>42</td>" in page
    assert "[redacted phone]" not in page
    assert "[redacted email]" not in page
