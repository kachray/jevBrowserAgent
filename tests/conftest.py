"""Shared fixtures: one Chromium per session, one fresh page per test."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import sync_playwright

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Browser, BrowserContext, Page, Playwright, Route

FIXTURES_DIR = Path(__file__).parent / "fixtures"
FIXTURE_ORIGIN = "https://hotel.test"


def serve_fixture(route: Route) -> None:
    """Serve tests/fixtures over https://hotel.test and abort every other request."""
    parts = urlsplit(route.request.url)
    if parts.scheme == "https" and parts.hostname == "hotel.test":
        root = FIXTURES_DIR.resolve()
        path = (root / parts.path.lstrip("/")).resolve()
        if path.is_relative_to(root) and path.is_file():
            route.fulfill(
                status=200,
                content_type="text/html; charset=utf-8",
                body=path.read_text(encoding="utf-8"),
            )
            return
    route.abort()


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
    context: BrowserContext = browser.new_context()
    context.route("**/*", serve_fixture)
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture
def fixture_url() -> Callable[[str], str]:
    """Return a helper that maps a fixture name to its served URL."""

    def build(name: str) -> str:
        """Resolve tests/fixtures/<name> to its https URL, or raise."""
        path = (FIXTURES_DIR / name).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"no such fixture: {path}")
        return f"{FIXTURE_ORIGIN}/{name}"

    return build