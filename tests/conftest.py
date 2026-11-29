"""Shared fixtures: one Chromium per session, one fresh page per test."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import sync_playwright

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Browser, Page, Playwright

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    """Launch one headless Chromium for the whole session."""
    playwright: Playwright = sync_playwright().start()
    try:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()
    finally:
        playwright.stop()


@pytest.fixture
def page(browser: Browser) -> Iterator[Page]:
    """Give each test a fresh context and page, closed afterwards."""
    context = browser.new_context()
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture
def fixture_url() -> Callable[[str], str]:
    """Return a helper that maps a fixture name to its file URL."""

    def build(name: str) -> str:
        """Resolve tests/fixtures/<name> to a file URL, or raise."""
        path = (FIXTURES_DIR / name).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"no such fixture: {path}")
        return path.as_uri()

    return build