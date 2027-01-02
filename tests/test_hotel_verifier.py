"""The hotel verifier judges the final page, whatever the loop reported."""

from __future__ import annotations

import pytest

from menu_browse.agent.loop import Decision, run
from menu_browse.verify.hotel import verify_hotel

HOTEL_PAGE = "hotel_page.html"
CITY = "Lisbon"
PROPERTY = "Harbour House"
FILTERS = ("Free cancellation", "Breakfast included", "Free Wi-Fi")

WRONG_CITY = "the search city does not match"
WRONG_FILTERS = "the applied filters do not match"
WRONG_URL = "the URL does not point at the property"
NO_DETAILS = "the property details are not shown"
UNREADABLE = "the page could not be read"


@pytest.fixture
def hotel(page, fixture_url):
    page.goto(fixture_url(HOTEL_PAGE))
    return page


def search(page, city=CITY, filters=FILTERS) -> None:
    page.get_by_label("City").fill(city)
    for name in filters:
        page.get_by_label(name).check()
    page.get_by_role("button", name="Search").click()


def open_property(page, name=PROPERTY) -> None:
    page.get_by_role("link", name=name).click()


def verify(page):
    return verify_hotel(page, city=CITY, filters=FILTERS, property_name=PROPERTY)


def test_finished_goal_passes(hotel) -> None:
    search(hotel)
    open_property(hotel)

    verdict = verify(hotel)

    assert verdict.passed
    assert verdict.failures == []


def test_untouched_page_fails_every_check(hotel) -> None:
    verdict = verify(hotel)

    assert not verdict.passed
    assert verdict.failures == [WRONG_CITY, WRONG_FILTERS, WRONG_URL, NO_DETAILS]


@pytest.mark.parametrize(
    ("city", "filters", "failure"),
    [
        ("Porto", FILTERS, WRONG_CITY),
        (CITY, FILTERS[:-1], WRONG_FILTERS),
        (CITY, (*FILTERS, "Pool"), WRONG_FILTERS),
    ],
    ids=["wrong city", "missing filter", "extra filter"],
)
def test_wrong_search_fails(hotel, city, filters, failure) -> None:
    search(hotel, city, filters)
    open_property(hotel)

    assert verify(hotel).failures == [failure]


def test_wrong_property_fails(hotel) -> None:
    search(hotel)
    open_property(hotel, "Garden Lodge")

    assert verify(hotel).failures == [WRONG_URL, NO_DETAILS]


def test_filter_checked_after_searching_does_not_count(hotel) -> None:
    search(hotel, filters=FILTERS[:-1])
    hotel.get_by_label(FILTERS[-1]).check()
    open_property(hotel)

    assert verify(hotel).failures == [WRONG_FILTERS]


def test_hidden_details_fail(hotel) -> None:
    search(hotel)
    open_property(hotel)
    hotel.locator("#harbour-house").evaluate("node => node.style.display = 'none'")

    assert verify(hotel).failures == [NO_DETAILS]


def test_unreadable_page_fails(hotel) -> None:
    hotel.close()

    verdict = verify(hotel)

    assert not verdict.passed
    assert verdict.failures == [UNREADABLE]


def test_early_done_from_the_source_does_not_pass(hotel) -> None:
    class SaysDone:
        def choose(self, snapshot, history=()):
            return Decision(kind="done", index=0)

    result = run(
        hotel,
        SaysDone(),
        max_steps=1,
        blocklist=(),
        allowlist=(("https", "hotel.test", None),),
        max_inert_steps=1,
    )

    assert result.state == "done"
    assert not verify(hotel).passed
