"""Smoke tests: Chromium launches and the four fixtures open."""

import pytest


def test_page_fixture_starts_on_about_blank(page) -> None:
    """The page fixture hands each test a fresh, unopened page."""
    assert page.url == "about:blank"


@pytest.mark.parametrize(
    ("file_name", "title"),
    [
        ("basic_page.html", "Basic page"),
        ("hidden_input_page.html", "Hidden input case"),
        ("disabled_submit_page.html", "Disabled submit page"),
        ("input_edge_cases_page.html", "Input edge cases"),
    ],
)
def test_fixture_opens_with_expected_title(page, fixture_url, file_name, title) -> None:
    """Each fixture opens from its file URL with the expected title."""
    page.goto(fixture_url(file_name))
    assert page.title() == title


def test_inner_text_skips_input_values(page, fixture_url) -> None:
    """innerText includes rendered text and omits input values."""
    page.goto(fixture_url("basic_page.html"))
    text = page.evaluate("document.body.innerText")
    assert "Welcome" in text
    assert "Lisbon" not in text