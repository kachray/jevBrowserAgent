"""DeciderDecisionSource: snapshot to request, validated answer to decision."""

import json

import pytest

from menu_browse.agent.decider_source import (
    CHECK_TARGET_INSTRUCTIONS,
    CLICK_TARGET_INSTRUCTIONS,
    MODEL,
    OPERATION_INSTRUCTIONS,
    PROMPT_VERSION,
    TYPE_TEXT_INSTRUCTIONS,
    TYPE_TEXT_TARGET,
    UNCHECK_TARGET_INSTRUCTIONS,
    DeciderDecisionSource,
)
from menu_browse.agent.loop import ActionEntry, Decision, DecisionError
from menu_browse.decider.client import DeciderClientError
from menu_browse.decider.contract import (
    ChoiceAnswer,
    DeciderClient,
    DecisionRequest,
    DecisionResponse,
    Usage,
)
from menu_browse.decider.fake import FakeDecider
from menu_browse.decider.validate import (
    ANSWER_NAMES_REASON,
    NON_FINITE_REASON,
    NOT_MAXIMUM_REASON,
    SUM_REASON,
    UNOFFERED_CHOICE_REASON,
    DeciderResponseError,
)
from menu_browse.snapshot import Control, Page, Snapshot


def _control(
    index: int,
    control_type: str = "button",
    label: str | None = "Go",
    current_value: str | None = None,
    disabled: bool = False,
    text_input_allowed: bool = False,
) -> Control:
    return Control(
        index=index,
        control_type=control_type,
        accessible_label=label,
        visible_text=None,
        role=None,
        input_type=None,
        current_value=current_value,
        disabled=disabled,
        visible=True,
        actionable=not disabled,
        text_input_allowed=text_input_allowed,
    )


def _page(
    url: str = "https://example.test/",
    title: str = "Example",
    text_summary: str = "Some text",
) -> Page:
    return Page(url=url, title=title, text_summary=text_summary)


def _snapshot(page: Page, controls: list[Control]) -> Snapshot:
    return Snapshot(
        page=page,
        controls=controls,
        fingerprint="sha256:" + "0" * 64,
        control_count=len(controls),
    )


class RecordingClient:
    """Record each request and hand it to an inner client."""

    def __init__(self, inner: DeciderClient) -> None:
        self._inner = inner
        self.requests: list[DecisionRequest] = []

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        self.requests.append(request)
        return self._inner.ask(request)


class StubClient:
    """Return one fixed response for every request."""

    def __init__(self, response: DecisionResponse) -> None:
        self._response = response

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        return self._response


def _answer(choice: str, probabilities: dict[str, float]) -> ChoiceAnswer:
    return ChoiceAnswer(
        type="choice",
        choice=choice,
        confidence=1.0,
        probabilities=probabilities,
    )


def _response(answers: dict[str, ChoiceAnswer]) -> DecisionResponse:
    return DecisionResponse(
        model=MODEL,
        answers=answers,
        usage=Usage(input_tokens=0, output_tokens=0),
    )


def _assert_decision_error(
    excinfo: pytest.ExceptionInfo[DecisionError], reason: str
) -> None:
    assert str(excinfo.value) == reason
    assert isinstance(excinfo.value.__cause__, DeciderResponseError)


def test_prompt_version_is_bumped() -> None:
    assert PROMPT_VERSION == "menubrowse.decider-source.v4"


def test_non_ascii_goal_and_controls_survive_in_state() -> None:
    controls = [_control(0, "button", "Café São")]
    page = _page("https://example.test/東京", "東京", "São Paulo")
    client = RecordingClient(FakeDecider([{"operation": "done", "click_target": "0"}]))
    source = DeciderDecisionSource(client, "Find São in 東京")
    source.choose(_snapshot(page, controls))

    state = client.requests[0].state
    assert state["goal"] == "Find São in 東京"
    assert state["url"] == "https://example.test/東京"
    assert state["title"] == "東京"
    assert state["text_summary"] == "São Paulo"
    assert state["controls"][0]["accessible_label"] == "Café São"


def test_request_model_and_state() -> None:
    controls = [
        _control(0, "link", "Home"),
        _control(1, "button", "Search"),
        _control(2, "text_input", "Check-in"),
        _control(3, "button", "Book", disabled=True),
    ]
    page = _page("https://example.test/rooms", "Rooms", "Rooms available")
    client = RecordingClient(FakeDecider([{"operation": "done", "click_target": "0"}]))
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(page, controls))

    assert len(client.requests) == 1
    request = client.requests[0]
    assert request.model == MODEL == "perplexity-ai/pplx-decider-v1.3"
    assert request.state == {
        "goal": "Find a room",
        "url": "https://example.test/rooms",
        "title": "Rooms",
        "text_summary": "Rooms available",
        "controls": [
            {
                "index": 0,
                "control_type": "link",
                "accessible_label": "Home",
                "current_value": None,
                "disabled": False,
            },
            {
                "index": 1,
                "control_type": "button",
                "accessible_label": "Search",
                "current_value": None,
                "disabled": False,
            },
            {
                "index": 2,
                "control_type": "text_input",
                "accessible_label": "Check-in",
                "current_value": None,
                "disabled": False,
            },
            {
                "index": 3,
                "control_type": "button",
                "accessible_label": "Book",
                "current_value": None,
                "disabled": True,
            },
        ],
        "history": [],
    }


def test_question_names_and_instructions() -> None:
    controls = [
        _control(0, "link", "Home"),
        _control(1, "button", "Search"),
        _control(2, "checkbox", "News", current_value="unchecked"),
        _control(3, "checkbox", "Terms", current_value="checked"),
    ]
    client = RecordingClient(
        FakeDecider(
            [
                {
                    "operation": "done",
                    "click_target": "0",
                    "check_target": "2",
                    "uncheck_target": "3",
                }
            ]
        )
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {
        "operation",
        "click_target",
        "check_target",
        "uncheck_target",
    }
    assert all(question.type == "choice" for question in questions.values())
    assert questions["operation"].instructions == OPERATION_INSTRUCTIONS
    assert questions["click_target"].instructions == CLICK_TARGET_INSTRUCTIONS
    assert questions["check_target"].instructions == CHECK_TARGET_INSTRUCTIONS
    assert questions["uncheck_target"].instructions == UNCHECK_TARGET_INSTRUCTIONS
    assert list(questions["operation"].criteria) == [
        "click",
        "check",
        "uncheck",
        "done",
        "blocked",
    ]
    assert questions["operation"].criteria == {
        "click": "click the chosen control",
        "check": "tick the chosen checkbox",
        "uncheck": "clear the chosen checkbox",
        "done": "the goal is met",
        "blocked": "the goal cannot be reached here",
    }


def test_target_criteria_use_index_and_description() -> None:
    controls = [
        _control(0, "link", "Home"),
        _control(1, "text_input", "Search box"),
        _control(2, "button", "Search"),
        _control(3, "checkbox", "Newsletter", current_value="unchecked"),
        _control(4, "checkbox", "Remember me", current_value="checked"),
        _control(5, "button", "Book", disabled=True),
    ]
    client = RecordingClient(
        FakeDecider(
            [
                {
                    "operation": "done",
                    "click_target": "0",
                    "check_target": "3",
                    "uncheck_target": "4",
                }
            ]
        )
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert questions["click_target"].criteria == {
        "0": "link: Home",
        "2": "button: Search",
    }
    assert questions["check_target"].criteria == {"3": "checkbox: Newsletter"}
    assert questions["uncheck_target"].criteria == {"4": "checkbox: Remember me"}


@pytest.mark.parametrize("label", [None, ""])
def test_control_without_label_describes_type_only(label: str | None) -> None:
    client = RecordingClient(FakeDecider([{"operation": "done", "click_target": "0"}]))
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), [_control(0, "button", label)]))

    questions = client.requests[0].questions
    assert questions["click_target"].criteria == {"0": "button"}


def test_unchecked_checkbox_offers_check_only() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done", "check_target": "0"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [_control(0, "checkbox", "News", current_value="unchecked")]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation", "check_target"}
    assert list(questions["operation"].criteria) == ["check", "done", "blocked"]


def test_checked_checkbox_offers_uncheck_only() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done", "uncheck_target": "0"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [_control(0, "checkbox", "Terms", current_value="checked")]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation", "uncheck_target"}
    assert list(questions["operation"].criteria) == ["uncheck", "done", "blocked"]


def test_checkbox_without_state_is_not_offered() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [_control(0, "checkbox", "News", current_value=None)]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation"}
    assert list(questions["operation"].criteria) == ["done", "blocked"]


def test_disabled_checkbox_is_not_offered() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [
        _control(0, "checkbox", "News", current_value="unchecked", disabled=True),
        _control(1, "checkbox", "Terms", current_value="checked", disabled=True),
    ]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation"}
    assert list(questions["operation"].criteria) == ["done", "blocked"]


def test_no_targets_omits_target_questions() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [
        _control(0, "text_input", "Search box"),
        _control(1, "button", "Book", disabled=True),
    ]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation"}
    assert list(questions["operation"].criteria) == ["done", "blocked"]


def test_target_options_capped_at_255_first_by_index() -> None:
    controls = [_control(i, "button", f"Go {i}") for i in range(299, -1, -1)]
    client = RecordingClient(FakeDecider([{"operation": "done", "click_target": "0"}]))
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    criteria = client.requests[0].questions["click_target"].criteria
    assert len(criteria) == 255
    assert set(criteria) == {str(i) for i in range(255)}
    assert "255" not in criteria
    assert criteria["0"] == "button: Go 0"


def test_click_decision() -> None:
    controls = [
        _control(0, "checkbox", "News", current_value="unchecked"),
        _control(1, "button", "Search"),
        _control(2, "checkbox", "Terms", current_value="checked"),
    ]
    client = FakeDecider(
        [
            {
                "operation": "click",
                "click_target": "1",
                "check_target": "0",
                "uncheck_target": "2",
            }
        ]
    )
    source = DeciderDecisionSource(client, "Find a room")
    decision = source.choose(_snapshot(_page(), controls))

    assert decision == Decision(kind="click", index=1)
    assert decision.text is None
    assert decision.wanted is None


def test_check_decision_sets_checked_true() -> None:
    controls = [
        _control(0, "button", "Search"),
        _control(3, "checkbox", "News", current_value="unchecked"),
        _control(4, "checkbox", "Terms", current_value="checked"),
    ]
    client = FakeDecider(
        [
            {
                "operation": "check",
                "click_target": "0",
                "check_target": "3",
                "uncheck_target": "4",
            }
        ]
    )
    source = DeciderDecisionSource(client, "Find a room")
    decision = source.choose(_snapshot(_page(), controls))

    assert decision == Decision(kind="set_checked", index=3, wanted=True)


def test_uncheck_decision_sets_checked_false() -> None:
    controls = [_control(4, "checkbox", "Terms", current_value="checked")]
    client = FakeDecider([{"operation": "uncheck", "uncheck_target": "4"}])
    source = DeciderDecisionSource(client, "Find a room")
    decision = source.choose(_snapshot(_page(), controls))

    assert decision == Decision(kind="set_checked", index=4, wanted=False)


def test_done_decision_uses_index_zero() -> None:
    client = FakeDecider([{"operation": "done", "click_target": "0"}])
    source = DeciderDecisionSource(client, "Find a room")
    decision = source.choose(_snapshot(_page(), [_control(0, "button", "Go")]))

    assert decision == Decision(kind="done", index=0)


def test_blocked_decision_uses_index_zero() -> None:
    client = FakeDecider([{"operation": "blocked"}])
    source = DeciderDecisionSource(client, "Find a room")
    decision = source.choose(_snapshot(_page(), []))

    assert decision == Decision(kind="blocked", index=0)


def test_one_request_per_choose() -> None:
    first_page = _page("https://example.test/a", "First", "First text")
    second_page = _page("https://example.test/b", "Second", "Second text")
    controls = [_control(0, "text_input", "Search box")]
    client = RecordingClient(
        FakeDecider([{"operation": "done"}, {"operation": "blocked"}])
    )
    source = DeciderDecisionSource(client, "Find a room")

    source.choose(_snapshot(first_page, controls))
    source.choose(_snapshot(second_page, controls))

    assert len(client.requests) == 2
    assert client.requests[0].state["url"] == "https://example.test/a"
    assert client.requests[0].state["title"] == "First"
    assert client.requests[0].state["goal"] == "Find a room"
    assert client.requests[1].state["url"] == "https://example.test/b"
    assert client.requests[1].state["title"] == "Second"
    assert client.requests[1].state["goal"] == "Find a room"


@pytest.mark.parametrize(
    ("answers", "reason"),
    [
        (
            {"operation": _answer("done", {"done": 0.7, "blocked": 0.2})},
            SUM_REASON,
        ),
        (
            {"wrong": _answer("done", {"done": 1.0, "blocked": 0.0})},
            ANSWER_NAMES_REASON,
        ),
        (
            {"operation": _answer("done", {"done": 0.4, "blocked": 0.6})},
            NOT_MAXIMUM_REASON,
        ),
        (
            {"operation": _answer("click", {"done": 1.0, "blocked": 0.0})},
            UNOFFERED_CHOICE_REASON,
        ),
        (
            {"operation": _answer("done", {"done": float("nan"), "blocked": 1.0})},
            NON_FINITE_REASON,
        ),
    ],
)
def test_invalid_response_becomes_decision_error(
    answers: dict[str, ChoiceAnswer], reason: str
) -> None:
    source = DeciderDecisionSource(StubClient(_response(answers)), "Find a room")
    with pytest.raises(DecisionError) as excinfo:
        source.choose(_snapshot(_page(), []))

    _assert_decision_error(excinfo, reason)


class FailingClient:
    """Raise one DeciderClientError for every request."""

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        raise DeciderClientError("the request failed with status 429")


def test_client_error_becomes_a_decision_error() -> None:
    source = DeciderDecisionSource(FailingClient(), "Find a room")
    with pytest.raises(DecisionError) as excinfo:
        source.choose(_snapshot(_page(), []))

    assert str(excinfo.value) == "the request failed with status 429"
    assert isinstance(excinfo.value.__cause__, DeciderClientError)


def test_invalid_unused_target_is_rejected() -> None:
    controls = [_control(0, "button", "Search"), _control(1, "button", "Help")]
    answers = {
        "operation": _answer("done", {"click": 0.0, "done": 1.0, "blocked": 0.0}),
        "click_target": _answer("0", {"0": 0.7, "1": 0.0}),
    }
    source = DeciderDecisionSource(StubClient(_response(answers)), "Find a room")
    with pytest.raises(DecisionError) as excinfo:
        source.choose(_snapshot(_page(), controls))

    _assert_decision_error(excinfo, SUM_REASON)


def _typed_input(index: int = 0, label: str | None = "City") -> Control:
    return _control(
        index, "text_input", label, text_input_allowed=True
    )


def test_actionable_text_input_offers_type_text() -> None:
    controls = [_control(0, "button", "Search"), _typed_input()]
    client = RecordingClient(
        FakeDecider(
            [
                {
                    "operation": "done",
                    "click_target": "0",
                    "type_text_target": "0",
                }
            ]
        )
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation", "click_target", TYPE_TEXT_TARGET}
    assert "type_text" in questions["operation"].criteria
    assert questions[TYPE_TEXT_TARGET].criteria == {
        "0": "text_input: City"
    }
    assert questions[TYPE_TEXT_TARGET].instructions == TYPE_TEXT_INSTRUCTIONS


def test_filled_text_input_is_still_offered_for_typing() -> None:
    controls = [
        _control(
            0,
            "text_input",
            "City",
            current_value="Lisbon",
            text_input_allowed=True,
        )
    ]
    client = RecordingClient(
        FakeDecider([{"operation": "done", "type_text_target": "0"}])
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert questions[TYPE_TEXT_TARGET].criteria == {
        "0": "text_input: City"
    }


def test_read_only_text_input_is_not_offered_for_typing() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [_control(0, "text_input", "City")]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation"}
    assert "type_text" not in questions["operation"].criteria


def test_disabled_text_input_is_not_offered_for_typing() -> None:
    client = RecordingClient(FakeDecider([{"operation": "done"}]))
    source = DeciderDecisionSource(client, "Find a room")
    controls = [
        _control(
            0,
            "text_input",
            "City",
            disabled=True,
            text_input_allowed=True,
        )
    ]
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {"operation"}
    assert "type_text" not in questions["operation"].criteria


def test_type_text_offered_alongside_other_targets() -> None:
    controls = [
        _control(0, "button", "Search"),
        _control(1, "checkbox", "News", current_value="unchecked"),
        _typed_input(2),
    ]
    client = RecordingClient(
        FakeDecider(
            [
                {
                    "operation": "done",
                    "click_target": "0",
                    "check_target": "1",
                    "type_text_target": "2",
                }
            ]
        )
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    questions = client.requests[0].questions
    assert set(questions) == {
        "operation",
        "click_target",
        "check_target",
        TYPE_TEXT_TARGET,
    }
    assert "type_text" in questions["operation"].criteria
    assert questions[TYPE_TEXT_TARGET].criteria == {
        "2": "text_input: City"
    }


def test_type_text_decision_is_a_fill_without_text() -> None:
    client = FakeDecider(
        [{"operation": "type_text", "type_text_target": "0"}]
    )
    source = DeciderDecisionSource(client, "Find a room")
    decision = source.choose(_snapshot(_page(), [_typed_input()]))

    assert decision == Decision(kind="fill", index=0, text=None, wanted=None)


def test_type_text_target_options_capped_at_255() -> None:
    controls = [
        _typed_input(i, f"Field {i}") for i in range(255, -1, -1)
    ]
    client = RecordingClient(
        FakeDecider([{"operation": "done", "type_text_target": "0"}])
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), controls))

    criteria = client.requests[0].questions[TYPE_TEXT_TARGET].criteria
    assert len(criteria) == 255
    assert set(criteria) == {str(i) for i in range(255)}
    assert "255" not in criteria


def _entry(label: str) -> ActionEntry:
    return ActionEntry(
        operation="click",
        control_type="button",
        accessible_label=label,
        page_changed=True,
    )


def _choose_recording(history=(), *, window: int | None = None):
    client = RecordingClient(
        FakeDecider([{"operation": "done", "click_target": "0"}])
    )
    source = DeciderDecisionSource(
        client, "Find a room", **({} if window is None else {"history_window": window})
    )
    source.choose(_snapshot(_page(), [_control(0, "button", "Go")]), history)
    return client.requests[0]


def test_history_is_sent_in_state_oldest_first() -> None:
    request = _choose_recording([_entry("First"), _entry("Second")])

    assert request.state["history"] == [
        {
            "operation": "click",
            "control_type": "button",
            "accessible_label": "First",
            "page_changed": True,
        },
        {
            "operation": "click",
            "control_type": "button",
            "accessible_label": "Second",
            "page_changed": True,
        },
    ]


def test_history_window_default_keeps_last_ten() -> None:
    history = [_entry(f"Item {i}") for i in range(12)]

    request = _choose_recording(history)

    labels = [entry["accessible_label"] for entry in request.state["history"]]
    assert labels == [f"Item {i}" for i in range(2, 12)]


def test_history_window_is_a_constructor_argument() -> None:
    history = [_entry(f"Item {i}") for i in range(5)]

    request = _choose_recording(history, window=2)

    labels = [entry["accessible_label"] for entry in request.state["history"]]
    assert labels == ["Item 3", "Item 4"]


def test_choose_without_history_sends_empty_history() -> None:
    client = RecordingClient(
        FakeDecider([{"operation": "done", "click_target": "0"}])
    )
    source = DeciderDecisionSource(client, "Find a room")
    source.choose(_snapshot(_page(), [_control(0, "button", "Go")]))

    assert client.requests[0].state["history"] == []


def test_history_entries_are_plain_dicts() -> None:
    request = _choose_recording(
        [
            ActionEntry(
                operation="type_text",
                control_type="text_input",
                accessible_label="City",
                page_changed=False,
            )
        ]
    )

    json.dumps(request.state)
    entries = request.state["history"]
    assert len(entries) == 1
    assert type(entries[0]) is dict
    assert set(entries[0]) == {
        "operation",
        "control_type",
        "accessible_label",
        "page_changed",
    }
