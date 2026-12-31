"""Verifier for the Wikipedia goal.

It reads the final page through its own Playwright calls, not through observe()
or the loop's result, so that a fault or a premature "done" there cannot also
produce a pass.
"""

from __future__ import annotations

from urllib.parse import unquote, urlsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page

from menu_browse.verify.hotel import Verdict

WRONG_URL = "the URL is not the target article"
WRONG_TITLE = "the article title is not shown"
NO_ARTICLE = "the article does not exist"
UNREADABLE = "the page could not be read"


def verify_wikipedia(page: Page, *, path: str, title: str) -> Verdict:
    """Judge whether the final page is the article at path titled title.

    The caller supplies the canonical path and display title; this module does
    not normalise titles into URLs. The URL must be https on en.wikipedia.org
    with exactly path and no query. A fragment is ignored. Percent-encoding is
    not compared: both the page path and the given path are percent-decoded
    before comparing, so a raw and an encoded spelling of the same path match.
    """
    try:
        heading = page.locator("#firstHeading")
        shown = heading.is_visible() and heading.inner_text().strip() == title
        missing = page.locator(".noarticletext")
        gone = missing.count() > 0 and missing.first.is_visible()
    except PlaywrightError:
        return Verdict(passed=False, failures=[UNREADABLE])

    url = urlsplit(page.url)
    failures = []
    if (
        url.scheme != "https"
        or url.hostname != "en.wikipedia.org"
        or url.port is not None
        or unquote(url.path) != unquote(path)
        or url.query
    ):
        failures.append(WRONG_URL)
    if not shown:
        failures.append(WRONG_TITLE)
    if gone:
        failures.append(NO_ARTICLE)
    return Verdict(passed=not failures, failures=failures)
