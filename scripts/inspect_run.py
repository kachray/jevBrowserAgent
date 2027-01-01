"""Render one recorded run from a trace database as a static offline HTML page.

The database is opened read-only and is never created or changed.
Exit codes: 0 ok, 1 unknown run, 2 missing database, empty trace or bad --out.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from menu_browse.inspector.render import render_run
from menu_browse.store.readonly import (
    MissingDatabaseError,
    RunNotFoundError,
    TraceReadError,
    latest_run_id,
    open_readonly,
    read_calls,
    read_events,
    read_run,
)
from menu_browse.store.trace import DEFAULT_TRACE_PATH


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render a recorded MenuBrowse run as static offline HTML."
    )
    parser.add_argument("--db", type=Path, default=DEFAULT_TRACE_PATH)
    parser.add_argument("--run", type=int, default=None)
    parser.add_argument(
        "--out", type=Path, default=Path("traces") / "inspector.html"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if not str(args.out).endswith(".html"):
        print("error: --out must end in .html", file=sys.stderr)
        return 2
    try:
        conn = open_readonly(args.db)
    except MissingDatabaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except TraceReadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        run_id = args.run if args.run is not None else latest_run_id(conn)
        run = read_run(conn, run_id)
        calls = read_calls(conn, run_id)
        events = read_events(conn, run_id)
    except RunNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except TraceReadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        conn.close()
    page = render_run(run, calls, events)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
