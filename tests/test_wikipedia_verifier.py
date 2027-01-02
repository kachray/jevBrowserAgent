"""The Wikipedia verifier judges the final page, whatever the loop reported.

No test reaches the network: every request is answered from a local fixture by
a catch-all route handler, and any unmapped request is aborted.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from menu_browse.agent.loop import Decision, run
from menu_browse.verify.wikipedia import verify_wikipedia

FIXTURES = Path(__file__).parent / "fixtures"
ARTICLE_URL = "https://en.wikipedia.org/wiki/Marigold_Lantern"
PATH = "/wiki/Marigold_Lantern"
TITLE = "Marigold Lantern"

ARTICLE = "wikipedia_article_page.html"
OTHER = "wikipedia_other_article_page.html"
SEARCH = "wikipedia_search_page.html"
MISSING = "wikipedia_missing_page.html"
DISAMBIG = "wikipedia_disambiguation_page.html"

WRONG_URL = "the URL is not the target article"
WRONG_TITLE = "the article title is not shown"
NO_ARTICLE = "the article does not exist"
UNREADABLE = "the page could not be read"


def open_page(page, url: str, fixture: str) -> None:
    """Serve fixture at url and open it, aborting every other request."""
    body = (FIXTURES / fixture).read_text(encoding="utf-8")
    wanted = url.split("#")[0]
    refused = []

    def handle(route):
        if route.request.url.split("#")[0] == wanted:
            route.fulfill(body=body, content_type="text/html; charset=utf-8")
        else:
            refused.append(route.request.url)
            route.abort()

    page.route("**/*", handle)
    page.goto(url)
    assert refused == []


def verify(page):
    return verify_wikipedia(page, path=PATH, title=TITLE)


def test_article_page_passes(page) -> None:
    open_page(page, ARTICLE_URL, ARTICLE)

    verdict = verify(page)

    assert verdict.passed
    assert verdict.failures == []


def test_fragment_does_not_fail(page) -> None:
    open_page(page, ARTICLE_URL + "#History", ARTICLE)

    assert verify(page).passed


def test_search_results_page_fails(page) -> None:
    open_page(page, ARTICLE_URL, SEARCH)

    assert verify(page).failures == [WRONG_TITLE]


def test_search_page_at_its_own_url_fails(page) -> None:
    open_page(
        page,
        "https://en.wikipedia.org/w/index.php?search=Marigold+Lantern",
        SEARCH,
    )

    assert verify(page).failures == [WRONG_URL, WRONG_TITLE]


@pytest.mark.parametrize(
    "path",
    [
        "/wiki/Marigold_Lantern_Festival",
        "/wiki/Marigold_Lantern_(disambiguation)",
        "/wiki/Marigold_Lanter",
        "/wiki/Marigold_Lantern/extra",
        "/wiki/Marigold_Lantern%20",
        "/Wiki/Marigold_Lantern",
    ],
    ids=["longer", "disambiguation", "typo", "subpage", "escaped space", "case"],
)
def test_wrong_article_url_fails(page, path) -> None:
    open_page(page, "https://en.wikipedia.org" + path, ARTICLE)

    failures = verify(page).failures

    assert WRONG_URL in failures


@pytest.mark.parametrize(
    "base",
    [
        "https://de.wikipedia.org",
        "https://en.m.wikipedia.org",
        "https://en.wikipedia.org.example.test",
        "https://en.wikipedia.org:8443",
    ],
    ids=["language", "mobile", "lookalike", "port"],
)
def test_wrong_host_fails(page, base) -> None:
    open_page(page, base + PATH, ARTICLE)

    assert verify(page).failures == [WRONG_URL]


def test_http_fails(page) -> None:
    open_page(page, "http://en.wikipedia.org" + PATH, ARTICLE)

    assert verify(page).failures == [WRONG_URL]


def test_query_string_fails(page) -> None:
    open_page(page, ARTICLE_URL + "?oldid=1", ARTICLE)

    assert verify(page).failures == [WRONG_URL]


def test_missing_article_fails(page) -> None:
    open_page(page, ARTICLE_URL, MISSING)

    assert verify(page).failures == [NO_ARTICLE]


def test_disambiguation_page_fails(page) -> None:
    open_page(page, ARTICLE_URL, DISAMBIG)

    assert verify(page).failures == [WRONG_TITLE]


def test_hidden_title_fails(page) -> None:
    open_page(page, ARTICLE_URL, ARTICLE)
    page.locator("#firstHeading").evaluate("node => node.style.display = 'none'")

    assert verify(page).failures == [WRONG_TITLE]


def test_other_article_content_under_target_url_fails(page) -> None:
    open_page(page, ARTICLE_URL, OTHER)

    assert verify(page).failures == [WRONG_TITLE]


@pytest.mark.parametrize(
    "path",
    ["/wiki/G\u00f6del's_test", "/wiki/G%C3%B6del%27s_test"],
    ids=["raw", "percent-encoded"],
)
def test_percent_encoding_does_not_matter(page, path) -> None:
    open_page(page, "https://en.wikipedia.org/wiki/G%C3%B6del%27s_test", ARTICLE)
    page.locator("#firstHeading").evaluate(
        "node => { node.textContent = \"G\\u00f6del's test\"; }"
    )

    verdict = verify_wikipedia(page, path=path, title="G\u00f6del's test")

    assert verdict.passed
    assert verdict.failures == []


def test_unreadable_page_fails(page) -> None:
    open_page(page, ARTICLE_URL, ARTICLE)
    page.close()

    verdict = verify(page)

    assert not verdict.passed
    assert verdict.failures == [UNREADABLE]


def test_early_done_from_the_source_does_not_pass(page) -> None:
    open_page(page, "https://en.wikipedia.org/w/index.php?search=Marigold", SEARCH)

    class SaysDone:
        def choose(self, snapshot, history=()):
            return Decision(kind="done", index=0)

    result = run(
        page,
        SaysDone(),
        max_steps=1,
        blocklist=(),
        allowlist=(("https", "en.wikipedia.org", None),),
        max_inert_steps=1,
    )

    assert result.state == "done"
    assert not verify(page).passed
