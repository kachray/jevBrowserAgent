"""Scripted decider client for offline tests. One pick mapping per call."""

from collections.abc import Mapping, Sequence

from menu_browse.decider.contract import (
    ChoiceAnswer,
    DecisionRequest,
    DecisionResponse,
    Usage,
)

EXHAUSTED_REASON = "no picks are left"
PICK_NAMES_REASON = "pick names do not match question names"
UNOFFERED_PICK_REASON = "a pick was not offered"


class FakeDeciderError(Exception):
    """FakeDecider had no answer for a request."""


class FakeDecider:
    """Answers each ask call from the next scripted pick mapping."""

    def __init__(self, picks: Sequence[Mapping[str, str]]) -> None:
        self._picks = list(picks)

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        """Consume one mapping and answer every question with full certainty."""
        if not self._picks:
            raise FakeDeciderError(EXHAUSTED_REASON)
        picks = self._picks.pop(0)
        if set(picks) != set(request.questions):
            raise FakeDeciderError(PICK_NAMES_REASON)
        answers: dict[str, ChoiceAnswer] = {}
        for name, question in request.questions.items():
            pick = picks[name]
            if pick not in question.criteria:
                raise FakeDeciderError(UNOFFERED_PICK_REASON)
            probabilities = {
                option: (1.0 if option == pick else 0.0)
                for option in question.criteria
            }
            answers[name] = ChoiceAnswer(
                type="choice",
                choice=pick,
                confidence=1.0,
                probabilities=probabilities,
            )
        return DecisionResponse(
            model=request.model,
            answers=answers,
            usage=Usage(input_tokens=0, output_tokens=0),
        )
