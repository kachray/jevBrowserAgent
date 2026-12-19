"""Tests for a failing fresh read in click, set_checked and fill."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from typed_browse import actions

if TYPE_CHECKING:
    from playwright.sync_api import Page

READ_FAILED = "the page could not be read"
TEST_TIMEOUT_MS = 1_000


def test_click_closed_page_returns_error(page: Page) -> None:
    """A closed page makes click return error, not raise."""
    page.close()
    result = actions.click(page, "fp", 0, timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "error"
    assert result.reason == READ_FAILED


def test_set_checked_closed_page_returns_error(page: Page) -> None:
    """A closed page makes set_checked return error, not raise."""
    page.close()
    result = actions.set_checked(page, "fp", 0, True, timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "error"
    assert result.reason == READ_FAILED


def test_fill_closed_page_returns_error(page: Page) -> None:
    """A closed page makes fill return error, not raise."""
    page.close()
    result = actions.fill(page, "fp", 0, "x", timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "error"
    assert result.reason == READ_FAILED


def test_non_playwright_read_error_propagates(
    page: Page, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An exception that is not a PlaywrightError is not caught."""

    def boom(_page: object) -> tuple[object, list[object]]:
        raise RuntimeError("not a Playwright error")

    monkeypatch.setattr(actions, "read_controls", boom)
    with pytest.raises(RuntimeError, match="not a Playwright error"):
        actions.click(page, "fp", 0, timeout_ms=TEST_TIMEOUT_MS)
