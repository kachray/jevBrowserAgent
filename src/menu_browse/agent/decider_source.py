"""Decider decision source: snapshot to decision request, answer to Decision."""

from collections.abc import Sequence

from menu_browse.agent.loop import ActionEntry, Decision, DecisionError
from menu_browse.decider.client import DeciderClientError
from menu_browse.decider.contract import (
    ChoiceQuestion,
    DeciderClient,
    DecisionRequest,
    DecisionResponse,
)
from menu_browse.decider.validate import DeciderResponseError, validate_response
from menu_browse.snapshot import Control, Snapshot

MODEL = "perplexity-ai/pplx-decider-v1.3"
PROMPT_VERSION = "menubrowse.decider-source.v4"
MAX_OPTIONS = 255

OPERATION = "operation"
CLICK_TARGET = "click_target"
CHECK_TARGET = "check_target"
UNCHECK_TARGET = "uncheck_target"
TYPE_TEXT_TARGET = "type_text_target"

OPERATION_INSTRUCTIONS = (
    "Pick the next step toward the goal. Pick done when the page shows the "
    "goal is met. Pick blocked when the page offers no way to reach it."
)
CLICK_TARGET_INSTRUCTIONS = "Pick the control to click next toward the goal."
CHECK_TARGET_INSTRUCTIONS = (
    "Pick the unchecked checkbox to tick next toward the goal."
)
UNCHECK_TARGET_INSTRUCTIONS = (
    "Pick the checked checkbox to clear next toward the goal."
)
TYPE_TEXT_INSTRUCTIONS = (
    "Pick the text input to type into next toward the goal."
)


def _describe(control: Control) -> str:
    if control.accessible_label:
        return f"{control.control_type}: {control.accessible_label}"
    return control.control_type


def _criteria(controls: list[Control]) -> dict[str, str]:
    chosen = sorted(controls, key=lambda control: control.index)[:MAX_OPTIONS]
    return {str(control.index): _describe(control) for control in chosen}


def _state(
    snapshot: Snapshot, goal: str, history: Sequence[ActionEntry] = ()
) -> dict[str, object]:
    return {
        "goal": goal,
        "url": snapshot.page.url,
        "title": snapshot.page.title,
        "text_summary": snapshot.page.text_summary,
        "controls": [
            {
                "index": control.index,
                "control_type": control.control_type,
                "accessible_label": control.accessible_label,
                "current_value": control.current_value,
                "disabled": control.disabled,
            }
            for control in snapshot.controls
        ],
        "history": [entry.model_dump() for entry in history],
    }


def _build_request(
    snapshot: Snapshot, goal: str, history: Sequence[ActionEntry] = ()
) -> DecisionRequest:
    actionable = [control for control in snapshot.controls if control.actionable]
    click = _criteria(
        [
            control
            for control in actionable
            if control.control_type in ("link", "button")
        ]
    )
    check = _criteria(
        [
            control
            for control in actionable
            if control.control_type == "checkbox"
            and control.current_value == "unchecked"
        ]
    )
    uncheck = _criteria(
        [
            control
            for control in actionable
            if control.control_type == "checkbox"
            and control.current_value == "checked"
        ]
    )
    type_text = _criteria(
        [
            control
            for control in actionable
            if control.control_type == "text_input"
            and control.text_input_allowed
        ]
    )

    operation: dict[str, str] = {}
    if click:
        operation["click"] = "click the chosen control"
    if check:
        operation["check"] = "tick the chosen checkbox"
    if uncheck:
        operation["uncheck"] = "clear the chosen checkbox"
    if type_text:
        operation["type_text"] = "type the chosen text input"
    operation["done"] = "the goal is met"
    operation["blocked"] = "the goal cannot be reached here"

    questions: dict[str, ChoiceQuestion] = {
        OPERATION: ChoiceQuestion(
            type="choice",
            instructions=OPERATION_INSTRUCTIONS,
            criteria=operation,
        )
    }
    if click:
        questions[CLICK_TARGET] = ChoiceQuestion(
            type="choice",
            instructions=CLICK_TARGET_INSTRUCTIONS,
            criteria=click,
        )
    if check:
        questions[CHECK_TARGET] = ChoiceQuestion(
            type="choice",
            instructions=CHECK_TARGET_INSTRUCTIONS,
            criteria=check,
        )
    if uncheck:
        questions[UNCHECK_TARGET] = ChoiceQuestion(
            type="choice",
            instructions=UNCHECK_TARGET_INSTRUCTIONS,
            criteria=uncheck,
        )
    if type_text:
        questions[TYPE_TEXT_TARGET] = ChoiceQuestion(
            type="choice",
            instructions=TYPE_TEXT_INSTRUCTIONS,
            criteria=type_text,
        )

    return DecisionRequest(
        model=MODEL, state=_state(snapshot, goal, history), questions=questions
    )


def _decision(response: DecisionResponse) -> Decision:
    answers = response.answers
    operation = answers[OPERATION].choice
    if operation == "click":
        return Decision(kind="click", index=int(answers[CLICK_TARGET].choice))
    if operation == "check":
        return Decision(
            kind="set_checked",
            index=int(answers[CHECK_TARGET].choice),
            wanted=True,
        )
    if operation == "uncheck":
        return Decision(
            kind="set_checked",
            index=int(answers[UNCHECK_TARGET].choice),
            wanted=False,
        )
    if operation == "type_text":
        return Decision(
            kind="fill", index=int(answers[TYPE_TEXT_TARGET].choice)
        )
    if operation == "done":
        return Decision(kind="done", index=0)
    return Decision(kind="blocked", index=0)


class DeciderDecisionSource:
    """Decision source backed by one decider request per step."""

    def __init__(
        self, client: DeciderClient, goal: str, *, history_window: int = 10
    ) -> None:
        self._client = client
        self._goal = goal
        self._history_window = history_window

    @property
    def goal(self) -> str:
        return self._goal

    def choose(
        self, snapshot: Snapshot, history: Sequence[ActionEntry] = ()
    ) -> Decision:
        recent = (
            list(history)[-self._history_window :]
            if self._history_window > 0
            else []
        )
        request = _build_request(snapshot, self._goal, recent)
        try:
            response = self._client.ask(request)
        except DeciderClientError as error:
            raise DecisionError(str(error)) from error
        try:
            validate_response(request, response)
        except DeciderResponseError as error:
            raise DecisionError(str(error)) from error
        return _decision(response)
