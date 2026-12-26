"""Response validation rules for the decider. Reasons are fixed strings."""

import math

from menu_browse.decider.contract import DecisionRequest, DecisionResponse

SUM_TOLERANCE = 0.02

ANSWER_NAMES_REASON = "answer names do not match question names"
UNOFFERED_CHOICE_REASON = "the chosen option was not offered"
PROBABILITY_KEYS_REASON = "probability keys do not match the offered options"
NON_FINITE_REASON = "a value is not finite"
OUT_OF_RANGE_REASON = "a value is outside 0 to 1"
SUM_REASON = "probabilities do not sum to 1"
NOT_MAXIMUM_REASON = "the chosen option does not have the highest probability"


class DeciderResponseError(ValueError):
    """A response broke a validation rule."""


def _check_finite(values: list[float]) -> None:
    if not all(math.isfinite(value) for value in values):
        raise DeciderResponseError(NON_FINITE_REASON)


def _check_range(values: list[float]) -> None:
    if not all(0.0 <= value <= 1.0 for value in values):
        raise DeciderResponseError(OUT_OF_RANGE_REASON)


def validate_response(
    request: DecisionRequest, response: DecisionResponse
) -> None:
    """Raise DeciderResponseError on the first broken rule, else return None."""
    if set(response.answers) != set(request.questions):
        raise DeciderResponseError(ANSWER_NAMES_REASON)
    for name, question in request.questions.items():
        answer = response.answers[name]
        offered = question.criteria
        if answer.choice not in offered:
            raise DeciderResponseError(UNOFFERED_CHOICE_REASON)
        if set(answer.probabilities) != set(offered):
            raise DeciderResponseError(PROBABILITY_KEYS_REASON)
        values = [*answer.probabilities.values(), answer.confidence]
        _check_finite(values)
        _check_range(values)
        if abs(math.fsum(answer.probabilities.values()) - 1.0) > SUM_TOLERANCE:
            raise DeciderResponseError(SUM_REASON)
        top = answer.probabilities[answer.choice]
        if any(value > top for value in answer.probabilities.values()):
            raise DeciderResponseError(NOT_MAXIMUM_REASON)
