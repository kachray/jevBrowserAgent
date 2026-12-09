"""Browser actions: the typed ActionResult and the click effect (slice a)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from pydantic import BaseModel, ConfigDict

from typed_browse.browser.observe import read_controls

if TYPE_CHECKING:
    from playwright.sync_api import ElementHandle
    from playwright.sync_api import Page as PlaywrightPage


class ActionResult(BaseModel):
    """Status and short reason for an attempted action."""

    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal[
        "done", "stale", "not_actionable", "bad_index", "blocked", "error"
    ]
    reason: str


DEFAULT_ACTION_TIMEOUT_MS = 10_000


def click(
    page: PlaywrightPage,
    fingerprint: str,
    index: int,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Click the observed control at index, on a fresh read of page.

    `fingerprint` is accepted per section 2 and is not compared until slice
    (d); an out-of-range index raises IndexError, a negative index picks from
    the end, and a failing read propagates uncaught.
    """
    _, handles = read_controls(page)
    try:
        return _click_handle(handles[index], timeout_ms)
    finally:
        for handle in reversed(handles):
            handle.dispose()


def _click_handle(handle: ElementHandle, timeout_ms: float) -> ActionResult:
    """Click one live handle and map a failure to a typed status."""
    try:
        handle.click(timeout=timeout_ms)
    except PlaywrightTimeoutError:
        return ActionResult(status="error", reason="the click timed out")
    except PlaywrightError as exc:
        if "Element is not attached to the DOM" in str(exc):
            return ActionResult(status="stale", reason="the element is not attached")
        return ActionResult(status="error", reason="the click failed")
    return ActionResult(status="done", reason="the click was dispatched")
