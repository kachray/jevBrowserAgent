"""The committed eval report must match a fresh offline run."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = REPO_ROOT / "evals" / "report.md"
SCRIPT_PATH = REPO_ROOT / "scripts" / "write_eval_report.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


write_eval_report = _load("write_eval_report", SCRIPT_PATH)


def test_eval_report_matches_a_fresh_run(page, fixture_url) -> None:
    fresh = write_eval_report.build_report(page, fixture_url)
    committed = REPORT_PATH.read_text(encoding="utf-8")

    assert fresh == committed, (
        "evals/report.md is out of date with a fresh run; "
        "run uv run python scripts/write_eval_report.py"
    )
