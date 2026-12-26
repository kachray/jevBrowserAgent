"""Offline tests for FakeDecider, the scripted decider client."""

import pytest

from menu_browse.decider.contract import (
    ChoiceQuestion,
    DecisionRequest,
    DecisionResponse,
)
from menu_browse.decider.fake import (
    EXHAUSTED_REASON,
    PICK_NAMES_REASON,
    UNOFFERED_PICK_REASON,
    FakeDecider,
    FakeDeciderError,
)
from menu_browse.decider.validate import validate_response


def _question(criteria: dict[str, str | None] | None = None) -> ChoiceQuestion:
    return ChoiceQuestion(
        type="choice",
        criteria=criteria if criteria is not None else {"a": None, "b": None},
    )


def _request(questions: dict[str, ChoiceQuestion] | None = None) -> DecisionRequest:
    return DecisionRequest(
        model="pplx-decider-v1.3",
        state="page text",
        questions=questions if questions is not None else {"pick": _question()},
    )


def _two_questions() -> DecisionRequest:
    return _request(
        {
            "first": _question({"a": None, "b": "when b"}),
            "second": _question({"x": None, "y": None, "z": None}),
        }
    )


def _assert_reason(excinfo: pytest.ExceptionInfo[FakeDeciderError], reason: str) -> None:
    assert str(excinfo.value) == reason


def test_fake_answers_every_question() -> None:
    request = _two_questions()
    fake = FakeDecider([{"first": "b", "second": "y"}])
    response = fake.ask(request)
    assert isinstance(response, DecisionResponse)
    assert set(response.answers) == {"first", "second"}
    first = response.answers["first"]
    assert first.choice == "b"
    assert first.confidence == 1.0
    assert first.probabilities == {"a": 0.0, "b": 1.0}
    second = response.answers["second"]
    assert second.choice == "y"
    assert second.confidence == 1.0
    assert second.probabilities == {"x": 0.0, "y": 1.0, "z": 0.0}
    assert response.usage.input_tokens == 0
    assert response.usage.output_tokens == 0
    assert response.model == request.model


def test_fake_uses_picks_in_order() -> None:
    request = _request()
    fake = FakeDecider([{"pick": "a"}, {"pick": "b"}])
    assert fake.ask(request).answers["pick"].choice == "a"
    assert fake.ask(request).answers["pick"].choice == "b"


def test_fake_response_passes_validation() -> None:
    request = _two_questions()
    fake = FakeDecider([{"first": "b", "second": "z"}])
    response = fake.ask(request)
    assert validate_response(request, response) is None


def test_fake_rejects_unoffered_pick() -> None:
    request = _request()
    fake = FakeDecider([{"pick": "c"}])
    with pytest.raises(FakeDeciderError) as excinfo:
        fake.ask(request)
    _assert_reason(excinfo, UNOFFERED_PICK_REASON)


def test_fake_rejects_wrong_question_names() -> None:
    request = _two_questions()
    missing = FakeDecider([{"first": "a"}])
    with pytest.raises(FakeDeciderError) as excinfo:
        missing.ask(request)
    _assert_reason(excinfo, PICK_NAMES_REASON)
    extra = FakeDecider([{"first": "a", "second": "x", "third": "a"}])
    with pytest.raises(FakeDeciderError) as excinfo:
        extra.ask(request)
    _assert_reason(excinfo, PICK_NAMES_REASON)
    renamed = FakeDecider([{"first": "a", "other": "x"}])
    with pytest.raises(FakeDeciderError) as excinfo:
        renamed.ask(request)
    _assert_reason(excinfo, PICK_NAMES_REASON)


def test_fake_raises_when_exhausted() -> None:
    request = _request()
    fake = FakeDecider([{"pick": "a"}])
    assert fake.ask(request).answers["pick"].choice == "a"
    with pytest.raises(FakeDeciderError) as excinfo:
        fake.ask(request)
    _assert_reason(excinfo, EXHAUSTED_REASON)
