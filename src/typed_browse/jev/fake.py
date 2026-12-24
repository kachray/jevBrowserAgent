"""Scripted Jev client for offline tests. One pick mapping per call."""

from collections.abc import Mapping, Sequence

from typed_browse.jev.contract import (
    ChoiceAnswer,
    SystemOneRequest,
    SystemOneResponse,
    Usage,
)

EXHAUSTED_REASON = "no picks are left"
PICK_NAMES_REASON = "pick names do not match question names"
UNOFFERED_PICK_REASON = "a pick was not offered"


class FakeJevError(Exception):
    """FakeJev had no answer for a request."""


class FakeJev:
    """Answers each ask call from the next scripted pick mapping."""

    def __init__(self, picks: Sequence[Mapping[str, str]]) -> None:
        self._picks = list(picks)

    def ask(self, request: SystemOneRequest) -> SystemOneResponse:
        """Consume one mapping and answer every question with full certainty."""
        if not self._picks:
            raise FakeJevError(EXHAUSTED_REASON)
        picks = self._picks.pop(0)
        if set(picks) != set(request.questions):
            raise FakeJevError(PICK_NAMES_REASON)
        answers: dict[str, ChoiceAnswer] = {}
        for name, question in request.questions.items():
            pick = picks[name]
            if pick not in question.criteria:
                raise FakeJevError(UNOFFERED_PICK_REASON)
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
        return SystemOneResponse(
            model=request.model,
            answers=answers,
            usage=Usage(input_tokens=0, output_tokens=0),
        )
