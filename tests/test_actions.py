"""Tests for click action (slice a) on the basic_page and click_effects_page fixtures.

Cases A1..A6 match section 11 slice (a) of docs/actions-spec.md.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from typed_browse.actions import _click_handle, click
from typed_browse.browser.observe import observe, read_controls

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page

    from typed_browse.snapshot import Snapshot

BASIC_PAGE = "basic_page.html"
CLICK_PAGE = "click_effects_page.html"
TEST_TIMEOUT_MS = 1_000


def _index_of(snapshot: Snapshot, label: str) -> int:
    """Return the index of the control whose accessible_label equals label.

    Fails the test with a clear message if none matches.
    """
    matches = [c for c in snapshot.controls if c.accessible_label == label]
    assert len(matches) == 1, (
        f"expected exactly one control with label {label!r}, found {len(matches)}"
    )
    return matches[0].index


def test_a1_basic_page_link_about_us(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A1: basic_page.html, link label "About us" navigates to fragment."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "About us")
    result = click(page, snapshot.fingerprint, index, timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "done"
    page.wait_for_load_state()
    after = observe(page)
    assert after.fingerprint != snapshot.fingerprint
    assert page.url.endswith("#about")


def test_a2_click_effects_page_probe_submit(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A2: click_effects_page.html, "Probe submit" submits form and changes URL."""
    page.goto(fixture_url(CLICK_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Probe submit")
    result = click(page, snapshot.fingerprint, index, timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "done"
    page.wait_for_load_state()
    assert "?probe=Probe+submit" in page.url
    after = observe(page)
    assert after.fingerprint != snapshot.fingerprint


def test_a3_click_effects_page_covered_button(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A3: click_effects_page.html, "Covered button" times out."""
    page.goto(fixture_url(CLICK_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Covered button")
    result = click(page, snapshot.fingerprint, index, timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "error"
    assert "timed out" in result.reason


def test_a4_click_effects_page_hidden_ancestor_button(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A4: click_effects_page.html, "Hidden ancestor button" times out.

    This expectation is temporary until the hidden-ancestor fix lands, after
    which the control is no longer indexed and the case must be rewritten.
    """
    page.goto(fixture_url(CLICK_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Hidden ancestor button")
    result = click(page, snapshot.fingerprint, index, timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "error"
    assert "timed out" in result.reason


def test_a5_click_effects_page_removable_button_removed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A5: click_effects_page.html, "Removable button" removed after read -> stale."""
    page.goto(fixture_url(CLICK_PAGE))
    snapshot, handles = read_controls(page)
    try:
        index = _index_of(snapshot, "Removable button")
        page.evaluate("document.getElementById('removable').remove()")
        result = _click_handle(handles[index], TEST_TIMEOUT_MS)
        assert result.status == "stale"
    finally:
        for h in reversed(handles):
            h.dispose()


def test_a6_click_effects_page_removable_button_reloaded(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A6: click_effects_page.html, "Removable button" reloaded after read -> stale."""
    page.goto(fixture_url(CLICK_PAGE))
    snapshot, handles = read_controls(page)
    try:
        index = _index_of(snapshot, "Removable button")
        page.reload()
        result = _click_handle(handles[index], TEST_TIMEOUT_MS)
        assert result.status == "stale"
    finally:
        for h in reversed(handles):
            h.dispose()