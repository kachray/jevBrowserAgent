"""Browser actions: ActionResult, click, set_checked and fill."""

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

_STALE_REASON = "the page changed since it was observed"


def _stale_result(
    fresh_fingerprint: str, fingerprint: str
) -> ActionResult | None:
    """Return a stale result when the fresh read differs, or None."""
    if fresh_fingerprint == fingerprint:
        return None
    return ActionResult(status="stale", reason=_STALE_REASON)


def click(
    page: PlaywrightPage,
    fingerprint: str,
    index: int,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Click the observed control at index, on a fresh read of page.

    `fingerprint` is compared with the fingerprint of the fresh read, and a
    mismatch returns stale before the index is used. An out-of-range index
    raises IndexError, a negative index picks from the end, and a failing read
    propagates uncaught.
    """
    fresh, handles = read_controls(page)
    try:
        stale = _stale_result(fresh.fingerprint, fingerprint)
        if stale is not None:
            return stale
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


_NOT_TAKEN_REASON = "the change was attempted and did not take"


def set_checked(
    page: PlaywrightPage,
    fingerprint: str,
    index: int,
    wanted: bool | None = None,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Set the observed checkbox at index to wanted, on a fresh read of page.

    `fingerprint` is compared with the fingerprint of the fresh read, and a
    mismatch returns stale before the index is used, and the control type is
    not checked until slice (e). A missing or non-boolean wanted returns error
    before the page is read, an int included; an out-of-range index raises
    IndexError, a negative index picks from the end, and a failing fresh read
    propagates uncaught, as in click. Unlike click, a failure of an is_checked
    read inside the handle step is mapped to a typed result by the same
    handlers as the change itself and does not propagate.
    """
    if not isinstance(wanted, bool):
        return ActionResult(status="error", reason="a wanted state is required")
    fresh, handles = read_controls(page)
    try:
        stale = _stale_result(fresh.fingerprint, fingerprint)
        if stale is not None:
            return stale
        return _set_checked_handle(handles[index], wanted, timeout_ms)
    finally:
        for handle in reversed(handles):
            handle.dispose()


def _set_checked_handle(
    handle: ElementHandle, wanted: bool, timeout_ms: float
) -> ActionResult:
    """Set one live checkbox handle and map a failure to a typed status."""
    try:
        if handle.is_checked() == wanted:
            return ActionResult(status="done", reason="the box was already set")
        handle.set_checked(wanted, timeout=timeout_ms)
        if handle.is_checked() != wanted:
            return ActionResult(status="error", reason=_NOT_TAKEN_REASON)
    except PlaywrightTimeoutError:
        return ActionResult(status="error", reason="the change timed out")
    except PlaywrightError as exc:
        if "Element is not attached to the DOM" in str(exc):
            return ActionResult(status="stale", reason="the element is not attached")
        if "did not change its state" in str(exc):
            return ActionResult(status="error", reason=_NOT_TAKEN_REASON)
        return ActionResult(status="error", reason="the change failed")
    return ActionResult(status="done", reason="the box was set")


def fill(
    page: PlaywrightPage,
    fingerprint: str,
    index: int,
    text: str | None = None,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Fill the observed text input at index with text, on a fresh read.

    `fingerprint` is compared with the fingerprint of the fresh read, and a
    mismatch returns stale before the index is used, and the control type is
    not checked until slice (e). A missing or non-string text returns error
    before the page is read; an empty string is a valid text and clears the
    field. An out-of-range index raises IndexError, a negative index picks
    from the end, and a failing fresh read propagates uncaught, as in click
    and set_checked.
    """
    if not isinstance(text, str):
        return ActionResult(status="error", reason="a text value is required")
    fresh, handles = read_controls(page)
    try:
        stale = _stale_result(fresh.fingerprint, fingerprint)
        if stale is not None:
            return stale
        return _fill_handle(handles[index], text, timeout_ms)
    finally:
        for handle in reversed(handles):
            handle.dispose()


def _fill_handle(
    handle: ElementHandle, text: str, timeout_ms: float
) -> ActionResult:
    """Fill one live handle and map a failure to a typed status."""
    try:
        handle.fill(text, timeout=timeout_ms)
    except PlaywrightTimeoutError:
        return ActionResult(status="error", reason="the fill timed out")
    except PlaywrightError as exc:
        if "Element is not attached to the DOM" in str(exc):
            return ActionResult(status="stale", reason="the element is not attached")
        return ActionResult(status="error", reason="the fill failed")
    return ActionResult(status="done", reason="the text was filled")
