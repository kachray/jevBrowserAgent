"""Label blocklist policy wrapper around act."""

from __future__ import annotations

from collections.abc import Collection

from playwright.sync_api import Page

from typed_browse.actions import DEFAULT_ACTION_TIMEOUT_MS, ActionResult, act
from typed_browse.snapshot import Control, Snapshot

BLOCKED_REASON = "the label is on the blocklist"


def _normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def label_blocked(control: Control | None, blocklist: Collection[str]) -> bool:
    """Return True when the control's label matches a blocklist entry."""
    if control is None or control.accessible_label is None:
        return False
    label = _normalize(control.accessible_label)
    return any(label == _normalize(entry) for entry in blocklist)


def guarded_act(
    page: Page,
    snapshot: Snapshot,
    index: int,
    kind: str,
    *,
    blocklist: Collection[str],
    text: str | None = None,
    wanted: bool | None = None,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Refuse a blocklisted label, otherwise call act unchanged."""
    control = next((c for c in snapshot.controls if c.index == index), None)
    if label_blocked(control, blocklist):
        return ActionResult(status="blocked", reason=BLOCKED_REASON)
    return act(
        page,
        snapshot.fingerprint,
        index,
        kind,
        text=text,
        wanted=wanted,
        timeout_ms=timeout_ms,
    )
