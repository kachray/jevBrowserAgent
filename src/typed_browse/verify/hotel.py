"""Verifier for the hotel fixture goal.

It reads the final page through its own Playwright calls, not through observe()
or the loop's result, so that a fault or a premature "done" there cannot also
produce a pass.
"""

from __future__ import annotations

from collections.abc import Collection
from urllib.parse import urlsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page
from pydantic import BaseModel, ConfigDict

WRONG_CITY = "the search city does not match"
WRONG_FILTERS = "the applied filters do not match"
WRONG_URL = "the URL does not point at the property"
NO_DETAILS = "the property details are not shown"
UNREADABLE = "the page could not be read"


class Verdict(BaseModel):
    """Whether the goal was met, and which checks failed if it was not."""

    model_config = ConfigDict(extra="forbid", strict=True)

    passed: bool
    failures: list[str]


def verify_hotel(
    page: Page,
    *,
    city: str,
    filters: Collection[str],
    property_name: str,
) -> Verdict:
    """Judge a search for city with exactly filters that opened property_name.

    City and filters are read from what the search applied, not from the form,
    so a box ticked after searching does not count. The property's section id
    is its name in lower case with hyphens for spaces.
    """
    section_id = "-".join(property_name.lower().split())
    try:
        applied_city = page.locator("#applied-city").all_inner_texts()
        applied_filters = page.locator("#applied-filters li").all_inner_texts()
        heading = page.locator(f"#{section_id} h2")
        shown = heading.is_visible() and heading.inner_text() == property_name
    except PlaywrightError:
        return Verdict(passed=False, failures=[UNREADABLE])

    failures = []
    if applied_city != [city]:
        failures.append(WRONG_CITY)
    if sorted(applied_filters) != sorted(filters):
        failures.append(WRONG_FILTERS)
    if urlsplit(page.url).fragment != section_id:
        failures.append(WRONG_URL)
    if not shown:
        failures.append(NO_DETAILS)
    return Verdict(passed=not failures, failures=failures)
