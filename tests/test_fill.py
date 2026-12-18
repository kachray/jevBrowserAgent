"""Tests for the fill action (slice c) on the basic_page fixture.

Cases C1, C2 and C5 match section 11 slice (c) of docs/actions-spec.md. The
other slice (c) cases are not covered here.

The module is imported rather than the name fill, so that before the action
exists these cases fail one by one instead of failing collection.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from typed_browse import actions
from typed_browse.browser.observe import observe

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page

    from typed_browse.snapshot import Snapshot

BASIC_PAGE = "basic_page.html"
TEST_TIMEOUT_MS = 1_000


def _index_of(snapshot: Snapshot, label: str) -> int:
    """Return the index of the control whose accessible_label equals label."""
    matches = [c for c in snapshot.controls if c.accessible_label == label]
    assert len(matches) == 1, f"expected one {label!r}, found {len(matches)}"
    return matches[0].index


def test_c1_fill_replaces_text(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C1: fill "Porto" replaces "Lisbon" in the City field."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "City")
    assert page.input_value("#city") == "Lisbon"
    result = actions.fill(
        page, snapshot.fingerprint, index, "Porto", timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "done"
    assert page.input_value("#city") == "Porto"
    assert "Porto" not in result.reason


def test_c2_empty_text_clears_the_field(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C2: fill with an empty string clears the City field."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "City")
    result = actions.fill(
        page, snapshot.fingerprint, index, "", timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "done"
    assert page.input_value("#city") == ""


def test_c5_missing_text_is_an_error(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C5: fill with no text returns error and leaves the field unchanged."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "City")
    result = actions.fill(
        page, snapshot.fingerprint, index, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "error"
    assert page.input_value("#city") == "Lisbon"


def test_c7_bool_text_is_an_error(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C7: fill with a boolean returns error and leaves the field unchanged."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "City")
    result = actions.fill(
        page, snapshot.fingerprint, index, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "error"
    assert page.input_value("#city") == "Lisbon"