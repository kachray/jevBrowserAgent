"""Policy wrapper around act: URL allowlist first, then the label blocklist."""

from __future__ import annotations

from collections.abc import Collection

from playwright.sync_api import Page

from menu_browse.actions import DEFAULT_ACTION_TIMEOUT_MS, ActionResult, act
from menu_browse.policy.blocklist import is_blocked
from menu_browse.policy.urls import URL_BLOCKED_REASON, Allowlist, is_allowed
from menu_browse.snapshot import Control, Snapshot

BLOCKED_REASON = "the label is on the blocklist"


def label_blocked(control: Control | None, blocklist: Collection[str]) -> bool:
    """Return True when the control's label matches a blocklist entry."""
    if control is None or control.accessible_label is None:
        return False
    return is_blocked(control.accessible_label, blocklist)


def guarded_act(
    page: Page,
    snapshot: Snapshot,
    index: int,
    kind: str,
    *,
    blocklist: Collection[str],
    allowlist: Allowlist,
    text: str | None = None,
    wanted: bool | None = None,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Refuse an off-list URL or a blocklisted label, otherwise call act."""
    if not is_allowed(snapshot.page.url, allowlist):
        return ActionResult(status="blocked", reason=URL_BLOCKED_REASON)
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
