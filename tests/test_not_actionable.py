"""Tests for the not_actionable and bad_index checks (slice e).

Cases B5, E1, E2, E3, C3 and C4 match section 11 slice (e) of
docs/actions-spec.md. The pairwise cases pin the check order: stale before
the index range, stale before the type pairing, and type before disabled.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from typed_browse import actions
from typed_browse.browser.observe import observe, read_controls

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page

    from typed_browse.snapshot import Snapshot

BASIC_PAGE = "basic_page.html"
DISABLED_PAGE = "disabled_submit_page.html"
READONLY_PAGE = "readonly_input_page.html"
TEST_TIMEOUT_MS = 1_000

BAD_INDEX = "the index is outside the page's controls"
WRONG_TYPE = "that action does not apply to this control type"
DISABLED = "the control is disabled"
READ_ONLY = "the text input is read-only"
STALE = "the page changed since it was observed"


def _index_of(snapshot: Snapshot, label: str) -> int:
    """Return the index of the control whose accessible_label equals label."""
    matches = [c for c in snapshot.controls if c.accessible_label == label]
    assert len(matches) == 1, f"expected one {label!r}, found {len(matches)}"
    return matches[0].index


def _state_of(page: Page, label: str) -> str | None:
    """Return current_value of the labelled control, from a fresh read."""
    snapshot = observe(page)
    return snapshot.controls[_index_of(snapshot, label)].current_value


def test_b5_click_checkbox_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """B5: click is not the action for a checkbox."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    subscribe = _index_of(snapshot, "Subscribe")
    result = actions.click(
        page, snapshot.fingerprint, subscribe, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == WRONG_TYPE
    assert _state_of(page, "Subscribe") == "unchecked"


def test_e1_click_disabled_button_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """E1: click on a disabled button is not actionable."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    submit = _index_of(snapshot, "Submit")
    result = actions.click(
        page, snapshot.fingerprint, submit, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == DISABLED


def test_e2_fill_link_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """E2: fill is not the action for a link."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    about = _index_of(snapshot, "About us")
    result = actions.fill(
        page, snapshot.fingerprint, about, "x", timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == WRONG_TYPE
    assert "#about" not in page.url


def test_e3_click_index_at_control_count_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """E3: control_count is outside the controls for click."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.click(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX
    assert "#about" not in page.url


def test_e3_set_checked_index_at_control_count_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """E3: control_count is outside the controls for set_checked."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.set_checked(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX
    assert _state_of(page, "Subscribe") == "unchecked"


def test_e3_fill_index_at_control_count_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """E3: control_count is outside the controls for fill."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.fill(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        "x",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX
    assert page.input_value("#city") == "Lisbon"


def test_negative_index_click_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A negative index is outside the controls for click."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.click(
        page, snapshot.fingerprint, -1, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX
    assert "#about" not in page.url


def test_negative_index_set_checked_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A negative index is outside the controls for set_checked."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.set_checked(
        page, snapshot.fingerprint, -1, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX
    assert _state_of(page, "Subscribe") == "unchecked"


def test_negative_index_fill_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A negative index is outside the controls for fill."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.fill(
        page, snapshot.fingerprint, -1, "x", timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX
    assert page.input_value("#city") == "Lisbon"


def test_c3_fill_readonly_input_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C3: fill on a read-only text input leaves it unchanged."""
    page.goto(fixture_url(READONLY_PAGE))
    snapshot = observe(page)
    account = _index_of(snapshot, "Account ID")
    result = actions.fill(
        page,
        snapshot.fingerprint,
        account,
        "B-0000",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "not_actionable"
    assert result.reason == READ_ONLY
    assert page.input_value("#account") == "A-1042"


def test_c4_fill_disabled_input_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C4: fill on a disabled text input leaves it unchanged."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    email = _index_of(snapshot, "Email")
    result = actions.fill(
        page,
        snapshot.fingerprint,
        email,
        "x",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "not_actionable"
    assert result.reason == DISABLED
    assert page.input_value("#email") == "locked"


def test_set_checked_disabled_checkbox_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """set_checked on a disabled checkbox is not actionable."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    locked = _index_of(snapshot, "Locked option")
    result = actions.set_checked(
        page,
        snapshot.fingerprint,
        locked,
        True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "not_actionable"
    assert result.reason == DISABLED
    assert _state_of(page, "Locked option") == "checked"


def test_stale_beats_bad_index_fill(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """stale is returned before the index range is checked."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    page.evaluate("document.getElementById('city').disabled = true")
    result = actions.fill(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        "x",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "stale"
    assert result.reason == STALE
    assert page.input_value("#city") == "Lisbon"


def test_stale_beats_bad_index_set_checked(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """stale is returned before the index range is checked."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    page.evaluate("document.getElementById('city').disabled = true")
    result = actions.set_checked(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "stale"
    assert result.reason == STALE
    assert _state_of(page, "Subscribe") == "unchecked"


def test_stale_beats_type_click_checkbox(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """stale is returned before the type pairing is checked."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    page.evaluate("document.getElementById('city').disabled = true")
    subscribe = _index_of(snapshot, "Subscribe")
    result = actions.click(
        page, snapshot.fingerprint, subscribe, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "stale"
    assert result.reason == STALE
    assert _state_of(page, "Subscribe") == "unchecked"
    assert "#about" not in page.url


def test_type_beats_disabled_click_disabled_checkbox(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """The type pairing is checked before the disabled state."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    locked = _index_of(snapshot, "Locked option")
    result = actions.click(
        page, snapshot.fingerprint, locked, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == WRONG_TYPE
    assert _state_of(page, "Locked option") == "checked"


def test_type_beats_disabled_fill_disabled_button(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """The type pairing is checked before the disabled state."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    submit = _index_of(snapshot, "Submit")
    result = actions.fill(
        page, snapshot.fingerprint, submit, "x", timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == WRONG_TYPE


def test_set_checked_link_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """set_checked is not the action for a link."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    about = _index_of(snapshot, "About us")
    result = actions.set_checked(
        page, snapshot.fingerprint, about, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == WRONG_TYPE
    assert "#about" not in page.url


def test_click_text_input_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """click is not the action for a text input."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    city = _index_of(snapshot, "City")
    result = actions.click(
        page, snapshot.fingerprint, city, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "not_actionable"
    assert result.reason == WRONG_TYPE
    assert page.input_value("#city") == "Lisbon"


def test_detached_set_checked_is_stale(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A detached node makes set_checked return stale, not wrong-type."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot, handles = read_controls(page)
    try:
        index = _index_of(snapshot, "Subscribe")
        handles[index].evaluate("el => el.remove()")
        result = actions._set_checked_handle(handles[index], True, TEST_TIMEOUT_MS)
        assert result.status == "stale"
        assert result.reason == "the element is not attached"
        assert result.reason != WRONG_TYPE
    finally:
        for h in reversed(handles):
            h.dispose()


def test_detached_fill_is_stale(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A detached node makes fill return stale, not wrong-type."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot, handles = read_controls(page)
    try:
        index = _index_of(snapshot, "City")
        page.reload()
        result = actions._fill_handle(handles[index], "Porto", TEST_TIMEOUT_MS)
        assert result.status == "stale"
        assert result.reason == "the element is not attached"
        assert result.reason != WRONG_TYPE
        assert page.input_value("#city") == "Lisbon"
    finally:
        for h in reversed(handles):
            h.dispose()