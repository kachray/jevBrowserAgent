"""Whole agent loop over the hotel fixture with FakeDecider, judged by the verifier."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from playwright.sync_api import Page

from menu_browse.agent.decider_source import OPERATION, DeciderDecisionSource
from menu_browse.agent.loop import SOURCE_DONE_REASON, LoopResult, run
from menu_browse.decider.contract import DecisionRequest, DecisionResponse
from menu_browse.decider.fake import EXHAUSTED_REASON, FakeDecider, FakeDeciderError
from menu_browse.llm.fake import FakeFieldText
from menu_browse.policy.blocklist import BLOCKLIST
from menu_browse.verify.hotel import NO_DETAILS, WRONG_URL, verify_hotel

HOTEL_PAGE = "hotel_page.html"
ALLOWLIST = (("https", "hotel.test", None),)
CITY = "Lisbon"
FILTERS = ("Free cancellation", "Breakfast included")
PROPERTY = "Harbour House"
GOAL = (
    "Search for a hotel in Lisbon with Free cancellation and Breakfast "
    "included, then open Harbour House."
)
MAX_INERT_STEPS = 3

TICK_FREE_CANCELLATION = {
    "operation": "check",
    "check_target": "checkbox: Free cancellation",
}
TICK_BREAKFAST = {
    "operation": "check",
    "check_target": "checkbox: Breakfast included",
}
CLICK_SEARCH = {"operation": "click", "click_target": "button: Search"}
CLICK_HARBOUR_HOUSE = {"operation": "click", "click_target": "link: Harbour House"}
DONE = {"operation": "done"}


class ScriptedDecider:
    """Turn description picks into offered option ids and record each request."""

    def __init__(self, script: Sequence[Mapping[str, str]]) -> None:
        self._script = list(script)
        self.requests: list[DecisionRequest] = []

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        self.requests.append(request)
        if not self._script:
            raise FakeDeciderError(EXHAUSTED_REASON)
        entry = self._script.pop(0)
        picks: dict[str, str] = {}
        for name, question in request.questions.items():
            wanted = entry.get(name)
            if wanted is None:
                picks[name] = next(iter(question.criteria))
            elif name == OPERATION:
                picks[name] = wanted
            else:
                matches = [
                    key
                    for key, description in question.criteria.items()
                    if description == wanted
                ]
                if len(matches) != 1:
                    raise AssertionError(
                        f"{wanted!r} matched {len(matches)} options of {name}"
                    )
                picks[name] = matches[0]
        return FakeDecider([picks]).ask(request)


def run_script(
    page: Page,
    script: Sequence[Mapping[str, str]],
    field_text: FakeFieldText | None = None,
) -> tuple[ScriptedDecider, LoopResult]:
    client = ScriptedDecider(script)
    result = run(
        page,
        DeciderDecisionSource(client, GOAL),
        max_steps=len(script) + 2,
        blocklist=BLOCKLIST,
        allowlist=ALLOWLIST,
        max_inert_steps=MAX_INERT_STEPS,
        field_text=field_text,
    )
    return client, result


def test_scripted_run_meets_the_hotel_goal(page, fixture_url) -> None:
    page.goto(fixture_url(HOTEL_PAGE))
    page.get_by_label("City").fill(CITY)
    script = [
        TICK_FREE_CANCELLATION,
        TICK_BREAKFAST,
        CLICK_SEARCH,
        CLICK_HARBOUR_HOUSE,
        DONE,
    ]

    client, result = run_script(page, script)

    assert result.state == "done"
    assert result.reason == SOURCE_DONE_REASON
    assert result.steps == len(script)
    assert len(client.requests) == len(script)
    verdict = verify_hotel(page, city=CITY, filters=FILTERS, property_name=PROPERTY)
    assert verdict.passed
    assert verdict.failures == []


def test_early_done_fails_the_hotel_verifier(page, fixture_url) -> None:
    page.goto(fixture_url(HOTEL_PAGE))
    page.get_by_label("City").fill(CITY)
    script = [
        TICK_FREE_CANCELLATION,
        TICK_BREAKFAST,
        CLICK_SEARCH,
        DONE,
    ]

    client, result = run_script(page, script)

    assert result.state == "done"
    assert result.reason == SOURCE_DONE_REASON
    assert result.steps == len(script)
    assert len(client.requests) == len(script)
    verdict = verify_hotel(page, city=CITY, filters=FILTERS, property_name=PROPERTY)
    assert not verdict.passed
    assert verdict.failures == [WRONG_URL, NO_DETAILS]


def test_scripted_run_types_the_city_and_meets_the_hotel_goal(
    page, fixture_url
) -> None:
    page.goto(fixture_url(HOTEL_PAGE))
    type_city = {
        "operation": "type_text",
        "type_text_target": "text_input: City",
    }
    script = [
        type_city,
        TICK_FREE_CANCELLATION,
        TICK_BREAKFAST,
        CLICK_SEARCH,
        CLICK_HARBOUR_HOUSE,
        DONE,
    ]
    helper = FakeFieldText(["Lisbon"])

    client, result = run_script(page, script, field_text=helper)

    assert result.state == "done"
    assert result.reason == SOURCE_DONE_REASON
    assert result.steps == len(script)
    assert len(client.requests) == len(script)
    assert helper.calls == [(GOAL, "City")]
    verdict = verify_hotel(page, city=CITY, filters=FILTERS, property_name=PROPERTY)
    assert verdict.passed
    assert verdict.failures == []


def test_request_after_search_carries_search_click(page, fixture_url) -> None:
    page.goto(fixture_url(HOTEL_PAGE))
    page.get_by_label("City").fill(CITY)
    script = [
        TICK_FREE_CANCELLATION,
        TICK_BREAKFAST,
        CLICK_SEARCH,
        CLICK_HARBOUR_HOUSE,
        DONE,
    ]

    client, result = run_script(page, script)

    assert result.state == "done"
    assert client.requests[0].state["history"] == []
    assert client.requests[3].state["history"][-1] == {
        "operation": "click",
        "control_type": "button",
        "accessible_label": "Search",
        "page_changed": True,
    }
