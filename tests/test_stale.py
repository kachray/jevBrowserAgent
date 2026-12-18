"""Tests for the stale-page check (slice d) on the basic_page fixture.

Cases D1..D4 match section 11 slice (d) of docs/actions-spec.md.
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


def _state_of(page: Page, label: str) -> str | None:
    """Return current_value of the labelled control, from a fresh read."""
    snapshot = observe(page)
    return snapshot.controls[_index_of(snapshot, label)].current_value


def test_d1_mismatched_fingerprint_is_stale(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """D1: a differing fingerprint returns stale and nothing is acted on."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    page.evaluate("document.getElementById('city').disabled = true")
    link = _index_of(snapshot, "About us")
    city = _index_of(snapshot, "City")
    subscribe = _index_of(snapshot, "Subscribe")

    clicked = actions.click(
        page, snapshot.fingerprint, link, timeout_ms=TEST_TIMEOUT_MS
    )
    assert clicked.status == "stale"
    assert "not attached" not in clicked.reason
    assert "#about" not in page.url

    filled = actions.fill(
        page, snapshot.fingerprint, city, "Porto", timeout_ms=TEST_TIMEOUT_MS
    )
    assert filled.status == "stale"
    assert "not attached" not in filled.reason
    assert page.input_value("#city") == "Lisbon"

    checked = actions.set_checked(
        page, snapshot.fingerprint, subscribe, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert checked.status == "stale"
    assert "not attached" not in checked.reason
    assert _state_of(page, "Subscribe") == "unchecked"


def test_d2_fill_is_not_stale_after_fill(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """D2: the fingerprint covers no values, so an earlier fill is not stale."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    city = _index_of(snapshot, "City")
    first = actions.fill(
        page, snapshot.fingerprint, city, "Porto", timeout_ms=TEST_TIMEOUT_MS
    )
    assert first.status == "done"
    second = actions.fill(
        page, snapshot.fingerprint, city, "Faro", timeout_ms=TEST_TIMEOUT_MS
    )
    assert second.status == "done"
    assert page.input_value("#city") == "Faro"


def test_d3_set_checked_is_not_stale_after_check(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """D3: the fingerprint covers no checked state, so an earlier check is not stale."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    subscribe = _index_of(snapshot, "Subscribe")
    first = actions.set_checked(
        page, snapshot.fingerprint, subscribe, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert first.status == "done"
    second = actions.set_checked(
        page, snapshot.fingerprint, subscribe, True, timeout_ms=TEST_TIMEOUT_MS
    )
    assert second.status == "done"
    assert "already set" in second.reason


def test_d4_stale_beats_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """D4: stale is returned before the index is used, even out of range."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    page.evaluate("document.getElementById('city').disabled = true")
    result = actions.click(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "stale"
    assert "#about" not in page.url
