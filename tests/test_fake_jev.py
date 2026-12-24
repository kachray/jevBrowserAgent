"""Offline tests for FakeJev, the scripted Jev client."""

import pytest

from typed_browse.jev.contract import (
    ChoiceQuestion,
    SystemOneRequest,
    SystemOneResponse,
)
from typed_browse.jev.fake import (
    EXHAUSTED_REASON,
    PICK_NAMES_REASON,
    UNOFFERED_PICK_REASON,
    FakeJev,
    FakeJevError,
)
from typed_browse.jev.validate import validate_response


def _question(criteria: dict[str, str | None] | None = None) -> ChoiceQuestion:
    return ChoiceQuestion(
        type="choice",
        criteria=criteria if criteria is not None else {"a": None, "b": None},
    )


def _request(questions: dict[str, ChoiceQuestion] | None = None) -> SystemOneRequest:
    return SystemOneRequest(
        model="jev-1.16.0",
        state="page text",
        questions=questions if questions is not None else {"pick": _question()},
    )


def _two_questions() -> SystemOneRequest:
    return _request(
        {
            "first": _question({"a": None, "b": "when b"}),
            "second": _question({"x": None, "y": None, "z": None}),
        }
    )


def _assert_reason(excinfo: pytest.ExceptionInfo[FakeJevError], reason: str) -> None:
    assert str(excinfo.value) == reason


def test_fake_answers_every_question() -> None:
    request = _two_questions()
    fake = FakeJev([{"first": "b", "second": "y"}])
    response = fake.ask(request)
    assert isinstance(response, SystemOneResponse)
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
    fake = FakeJev([{"pick": "a"}, {"pick": "b"}])
    assert fake.ask(request).answers["pick"].choice == "a"
    assert fake.ask(request).answers["pick"].choice == "b"


def test_fake_response_passes_validation() -> None:
    request = _two_questions()
    fake = FakeJev([{"first": "b", "second": "z"}])
    response = fake.ask(request)
    assert validate_response(request, response) is None


def test_fake_rejects_unoffered_pick() -> None:
    request = _request()
    fake = FakeJev([{"pick": "c"}])
    with pytest.raises(FakeJevError) as excinfo:
        fake.ask(request)
    _assert_reason(excinfo, UNOFFERED_PICK_REASON)


def test_fake_rejects_wrong_question_names() -> None:
    request = _two_questions()
    missing = FakeJev([{"first": "a"}])
    with pytest.raises(FakeJevError) as excinfo:
        missing.ask(request)
    _assert_reason(excinfo, PICK_NAMES_REASON)
    extra = FakeJev([{"first": "a", "second": "x", "third": "a"}])
    with pytest.raises(FakeJevError) as excinfo:
        extra.ask(request)
    _assert_reason(excinfo, PICK_NAMES_REASON)
    renamed = FakeJev([{"first": "a", "other": "x"}])
    with pytest.raises(FakeJevError) as excinfo:
        renamed.ask(request)
    _assert_reason(excinfo, PICK_NAMES_REASON)


def test_fake_raises_when_exhausted() -> None:
    request = _request()
    fake = FakeJev([{"pick": "a"}])
    assert fake.ask(request).answers["pick"].choice == "a"
    with pytest.raises(FakeJevError) as excinfo:
        fake.ask(request)
    _assert_reason(excinfo, EXHAUSTED_REASON)
