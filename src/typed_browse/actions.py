"""Browser actions: ActionResult, click, set_checked and fill.

`act` is the dispatcher over click, set_checked and fill.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from pydantic import BaseModel, ConfigDict

from typed_browse.browser.observe import read_controls

if TYPE_CHECKING:
    from playwright.sync_api import ElementHandle
    from playwright.sync_api import Page as PlaywrightPage

    from typed_browse.snapshot import Control


class ActionResult(BaseModel):
    """Status and short reason for an attempted action."""

    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal[
        "done", "stale", "not_actionable", "bad_index", "blocked", "error"
    ]
    reason: str


DEFAULT_ACTION_TIMEOUT_MS = 10_000

ActionKind = Literal["click", "set_checked", "fill"]

_ALLOWED_TYPES: dict[ActionKind, tuple[str, ...]] = {
    "click": ("link", "button"),
    "set_checked": ("checkbox",),
    "fill": ("text_input",),
}

_STALE_REASON = "the page changed since it was observed"
_BAD_INDEX_REASON = "the index is outside the page's controls"
_WRONG_TYPE_REASON = "that action does not apply to this control type"
_DISABLED_REASON = "the control is disabled"
_READ_ONLY_REASON = "the text input is read-only"
_READ_FAILED_REASON = "the page could not be read"


def _stale_result(
    fresh_fingerprint: str, fingerprint: str
) -> ActionResult | None:
    """Return a stale result when the fresh read differs, or None."""
    if fresh_fingerprint == fingerprint:
        return None
    return ActionResult(status="stale", reason=_STALE_REASON)


def _bad_index_result(control_count: int, index: int) -> ActionResult | None:
    """Return a bad_index result when index is outside the controls."""
    if 0 <= index < control_count:
        return None
    return ActionResult(status="bad_index", reason=_BAD_INDEX_REASON)


def _refusal(kind: ActionKind, control: Control) -> ActionResult | None:
    """Return the not_actionable refusal for this kind and control, or None."""
    if control.control_type not in _ALLOWED_TYPES[kind]:
        return ActionResult(status="not_actionable", reason=_WRONG_TYPE_REASON)
    if control.disabled:
        return ActionResult(status="not_actionable", reason=_DISABLED_REASON)
    if kind == "fill" and not control.text_input_allowed:
        return ActionResult(status="not_actionable", reason=_READ_ONLY_REASON)
    return None


def click(
    page: PlaywrightPage,
    fingerprint: str,
    index: int,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Click the observed control at index, on a fresh read of page.

    `fingerprint` is compared with the fingerprint of the fresh read, and a
    mismatch returns stale before the index is used. An index outside the
    controls returns bad_index; a control that is not a link or button, or is
    disabled, returns not_actionable. A failing read returns error when it
    raises PlaywrightError; any other exception still propagates uncaught.
    """
    try:
        fresh, handles = read_controls(page)
    except PlaywrightError:
        return ActionResult(status="error", reason=_READ_FAILED_REASON)
    try:
        stale = _stale_result(fresh.fingerprint, fingerprint)
        if stale is not None:
            return stale
        bad = _bad_index_result(len(fresh.controls), index)
        if bad is not None:
            return bad
        refused = _refusal("click", fresh.controls[index])
        if refused is not None:
            return refused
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
    mismatch returns stale before the index is used, and the checks run before
    the already-set shortcut. A missing or non-boolean wanted returns error
    before the page is read, an int included; an index outside the controls
    returns bad_index; a control that is not a checkbox, or is disabled,
    returns not_actionable; a failing fresh read returns error when it
    raises PlaywrightError, as in click, and any other exception still
    propagates uncaught. Unlike click, a failure of an is_checked read
    inside the handle step is mapped to a typed result by the same
    handlers as the change itself and does not propagate.
    """
    if not isinstance(wanted, bool):
        return ActionResult(status="error", reason="a wanted state is required")
    try:
        fresh, handles = read_controls(page)
    except PlaywrightError:
        return ActionResult(status="error", reason=_READ_FAILED_REASON)
    try:
        stale = _stale_result(fresh.fingerprint, fingerprint)
        if stale is not None:
            return stale
        bad = _bad_index_result(len(fresh.controls), index)
        if bad is not None:
            return bad
        refused = _refusal("set_checked", fresh.controls[index])
        if refused is not None:
            return refused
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
    mismatch returns stale before the index is used. A missing or non-string
    text returns error before the page is read; an empty string is a valid
    text and clears the field. An index outside the controls returns
    bad_index; a control that is not a text input, or is disabled or
    read-only, returns not_actionable. A failing fresh read returns error
    when it raises PlaywrightError, as in click and set_checked; any other
    exception still propagates uncaught.
    """
    if not isinstance(text, str):
        return ActionResult(status="error", reason="a text value is required")
    try:
        fresh, handles = read_controls(page)
    except PlaywrightError:
        return ActionResult(status="error", reason=_READ_FAILED_REASON)
    try:
        stale = _stale_result(fresh.fingerprint, fingerprint)
        if stale is not None:
            return stale
        bad = _bad_index_result(len(fresh.controls), index)
        if bad is not None:
            return bad
        refused = _refusal("fill", fresh.controls[index])
        if refused is not None:
            return refused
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


_ACT_KINDS = ("click", "set_checked", "fill")
_UNKNOWN_KIND_REASON = "that action kind is not known"
_CLICK_ARGUMENTS_REASON = "a click takes no text or wanted state"
_FILL_ARGUMENTS_REASON = "a fill takes no wanted state"
_SET_CHECKED_ARGUMENTS_REASON = "a set_checked takes no text"


def act(
    page: PlaywrightPage,
    fingerprint: str,
    index: int,
    kind: str,
    text: str | None = None,
    wanted: bool | None = None,
    timeout_ms: float = DEFAULT_ACTION_TIMEOUT_MS,
) -> ActionResult:
    """Dispatch to click, set_checked or fill after checking the arguments.

    An unknown kind, a click with text or a wanted state, a fill with a
    wanted state, or a set_checked with text returns error before the page is
    read. Reasons are fixed literals, so they never contain the text. Any
    other call is delegated unchanged, so the target's own checks still
    apply. act never retries, and never returns blocked: the policy layer
    wraps act and is the only producer of blocked.
    """
    if kind not in _ACT_KINDS:
        return ActionResult(status="error", reason=_UNKNOWN_KIND_REASON)
    if kind == "click" and (text is not None or wanted is not None):
        return ActionResult(status="error", reason=_CLICK_ARGUMENTS_REASON)
    if kind == "fill" and wanted is not None:
        return ActionResult(status="error", reason=_FILL_ARGUMENTS_REASON)
    if kind == "set_checked" and text is not None:
        return ActionResult(status="error", reason=_SET_CHECKED_ARGUMENTS_REASON)
    if kind == "click":
        return click(page, fingerprint, index, timeout_ms)
    if kind == "fill":
        return fill(page, fingerprint, index, text, timeout_ms)
    return set_checked(page, fingerprint, index, wanted, timeout_ms)
