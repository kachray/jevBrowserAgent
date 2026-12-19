"""Tests for observe(page) on the hidden_ancestor_page fixture."""

from __future__ import annotations

from typing import TYPE_CHECKING

from typed_browse.browser.observe import observe

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page

HIDDEN_ANCESTOR_PAGE = "hidden_ancestor_page.html"
EXPECTED_LABELS = ["Visible control", "Open details control", "Opt back in control"]


def test_display_none_grandparent_is_not_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A control inside a display: none grandparent is not indexed."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Display none grandparent control" not in labels


def test_hidden_attribute_is_not_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A control inside an ancestor with the hidden attribute is not indexed."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Hidden attribute control" not in labels


def test_closed_details_is_not_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A control inside a closed <details> is not indexed."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Closed details control" not in labels


def test_content_visibility_hidden_is_not_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A control inside a content-visibility: hidden ancestor is not indexed."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Content visibility control" not in labels


def test_visibility_hidden_ancestor_is_not_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """A control inside a visibility: hidden ancestor is not indexed.

    Already passes today, kept as a regression test.
    """
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Visibility hidden control" not in labels


def test_only_visible_controls_are_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """Only the three visible controls are indexed, in document order."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert labels == EXPECTED_LABELS
    assert snapshot.control_count == 3


def test_visible_control_is_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """Visible control is indexed at index 0."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Visible control" in labels
    assert snapshot.controls[0].accessible_label == "Visible control"
    assert snapshot.controls[0].visible is True


def test_open_details_control_is_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """Open details control is indexed and visible."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Open details control" in labels
    assert snapshot.controls[labels.index("Open details control")].visible is True


def test_opt_back_in_control_is_indexed(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """Opt back in control is indexed and visible."""
    page.goto(fixture_url(HIDDEN_ANCESTOR_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Opt back in control" in labels
    assert snapshot.controls[labels.index("Opt back in control")].visible is True
