"""Tests for the set_checked action (slice b) on the checkbox_rules_page fixture.

Cases B1..B4 and B6 match section 11 slice (b) of docs/actions-spec.md. B5
belongs to slice (e).

The module is imported rather than the name set_checked, so that before the
action exists these cases fail one by one instead of failing collection.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from typed_browse import actions
from typed_browse.browser.observe import observe

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page

    from typed_browse.snapshot import Snapshot

CHECKBOX_PAGE = "checkbox_rules_page.html"
TEST_TIMEOUT_MS = 1_000


def _index_of(snapshot: Snapshot, label: str) -> int:
    """Return the index of the control whose accessible_label equals label."""
    matches = [c for c in snapshot.controls if c.accessible_label == label]
    assert len(matches) == 1, (
        f"expected exactly one control with label {label!r}, found {len(matches)}"
    )
    return matches[0].index


def _counter_of(page: Page, box_id: str) -> str:
    """Return the click counter of the box with that element id."""
    return page.inner_text(f"#{box_id}-count").strip()


def _state_of(page: Page, label: str) -> str | None:
    """Return current_value of the labelled control, from a fresh read."""
    snapshot = observe(page)
    return snapshot.controls[_index_of(snapshot, label)].current_value


def test_b1_unchecked_box_asked_true(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """B1: "Newsletter" starts unchecked; set_checked(True) checks it."""
    page.goto(fixture_url(CHECKBOX_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Newsletter")
    assert _counter_of(page, "newsletter") == "0"
    result = actions.set_checked(
        page, snapshot.fingerprint, index, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "done"
    assert _counter_of(page, "newsletter") == "1"
    assert _state_of(page, "Newsletter") == "checked"


def test_b2_checked_box_asked_true(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """B2: "Terms" starts checked; set_checked(True) clicks nothing."""
    page.goto(fixture_url(CHECKBOX_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Terms")
    result = actions.set_checked(
        page, snapshot.fingerprint, index, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "done"
    assert "already set" in result.reason
    assert _counter_of(page, "terms") == "0"
    assert _state_of(page, "Terms") == "checked"


def test_b3_unchecked_box_asked_false(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """B3: "Newsletter" starts unchecked; set_checked(False) clicks nothing."""
    page.goto(fixture_url(CHECKBOX_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Newsletter")
    result = actions.set_checked(
        page, snapshot.fingerprint, index, False, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "done"
    assert "already set" in result.reason
    assert _counter_of(page, "newsletter") == "0"
    assert _state_of(page, "Newsletter") == "unchecked"


def test_b4_prevented_box_asked_true(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """B4: the "Locked" box prevents the change, so the result is error.

    The counter moving proves a change was attempted, and the reason is not
    the already-set reason, so it does not claim nothing happened.
    """
    page.goto(fixture_url(CHECKBOX_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Locked")
    result = actions.set_checked(
        page, snapshot.fingerprint, index, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "error"
    assert "already set" not in result.reason
    assert "attempted" in result.reason
    assert _counter_of(page, "locked") == "1"
    assert _state_of(page, "Locked") == "unchecked"


def test_b6_no_boolean_is_an_error(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """B6: set_checked with no boolean returns error before any change."""
    page.goto(fixture_url(CHECKBOX_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Newsletter")
    result = actions.set_checked(
        page, snapshot.fingerprint, index, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "error"
    assert _counter_of(page, "newsletter") == "0"
    assert _state_of(page, "Newsletter") == "unchecked"
