"""Response validation rules for the decider, offline with hand-built models."""

import pytest
from pydantic import ValidationError

from menu_browse.decider.contract import (
    ChoiceAnswer,
    ChoiceQuestion,
    DecisionRequest,
    DecisionResponse,
    Usage,
)
from menu_browse.decider.validate import (
    ANSWER_NAMES_REASON,
    NON_FINITE_REASON,
    NOT_MAXIMUM_REASON,
    OUT_OF_RANGE_REASON,
    PROBABILITY_KEYS_REASON,
    SUM_REASON,
    UNOFFERED_CHOICE_REASON,
    DeciderResponseError,
    validate_response,
)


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


def _answer(
    choice: str = "a",
    confidence: float = 0.9,
    probabilities: dict[str, float] | None = None,
) -> ChoiceAnswer:
    return ChoiceAnswer(
        type="choice",
        choice=choice,
        confidence=confidence,
        probabilities=(
            probabilities if probabilities is not None else {"a": 0.9, "b": 0.1}
        ),
    )


def _response(
    answers: dict[str, ChoiceAnswer] | None = None,
) -> DecisionResponse:
    return DecisionResponse(
        model="pplx-decider-v1.3",
        answers=answers if answers is not None else {"pick": _answer()},
        usage=Usage(input_tokens=10, output_tokens=5),
    )


def _assert_reason(excinfo: pytest.ExceptionInfo[DeciderResponseError], reason: str) -> None:
    assert str(excinfo.value) == reason


def _payload() -> dict[str, object]:
    return {
        "model": "pplx-decider-v1.3",
        "answers": {
            "pick": {
                "type": "choice",
                "choice": "a",
                "confidence": 0.9,
                "probabilities": {"a": 0.9, "b": 0.1},
            }
        },
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def test_valid_response_passes() -> None:
    three = {"a": None, "b": "when b", "c": "when c"}
    request = _request({"first": _question(three), "second": _question()})
    response = _response(
        {
            "first": _answer("b", 0.5, {"a": 0.25, "b": 0.5, "c": 0.25}),
            "second": _answer(),
        }
    )
    assert validate_response(request, response) is None


def test_missing_answer_rejected() -> None:
    request = _request({"first": _question(), "second": _question()})
    response = _response({"first": _answer()})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, ANSWER_NAMES_REASON)


def test_extra_answer_rejected() -> None:
    request = _request({"first": _question()})
    response = _response({"first": _answer(), "other": _answer()})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, ANSWER_NAMES_REASON)


def test_unoffered_choice_rejected() -> None:
    request = _request()
    response = _response({"pick": _answer("c")})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, UNOFFERED_CHOICE_REASON)


def test_probability_keys_must_match() -> None:
    request = _request()
    missing = _response({"pick": _answer("a", 0.9, {"a": 1.0})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, missing)
    _assert_reason(excinfo, PROBABILITY_KEYS_REASON)
    extra = _response({"pick": _answer("a", 0.9, {"a": 1.0, "b": 0.0, "c": 0.0})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, extra)
    _assert_reason(excinfo, PROBABILITY_KEYS_REASON)


def test_non_finite_value_rejected() -> None:
    request = _request()
    nan = float("nan")
    response = _response({"pick": _answer("a", 0.9, {"a": nan, "b": nan})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, NON_FINITE_REASON)
    response = _response({"pick": _answer("a", float("inf"), {"a": 0.9, "b": 0.1})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, NON_FINITE_REASON)


def test_out_of_range_value_rejected() -> None:
    request = _request()
    negative = _response({"pick": _answer("a", 0.9, {"a": 1.1, "b": -0.1})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, negative)
    _assert_reason(excinfo, OUT_OF_RANGE_REASON)
    over = _response({"pick": _answer("a", 0.9, {"a": 1.1, "b": 0.0})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, over)
    _assert_reason(excinfo, OUT_OF_RANGE_REASON)
    confidence = _response({"pick": _answer("a", 1.5, {"a": 0.9, "b": 0.1})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, confidence)
    _assert_reason(excinfo, OUT_OF_RANGE_REASON)


def test_sum_outside_tolerance_rejected() -> None:
    request = _request()
    response = _response({"pick": _answer("a", 0.9, {"a": 0.7, "b": 0.2})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, SUM_REASON)


def test_sum_within_tolerance_passes() -> None:
    request = _request()
    response = _response({"pick": _answer("a", 0.9, {"a": 0.6, "b": 0.41})})
    assert validate_response(request, response) is None


def test_choice_below_maximum_rejected() -> None:
    request = _request()
    response = _response({"pick": _answer("a", 0.4, {"a": 0.4, "b": 0.6})})
    with pytest.raises(DeciderResponseError) as excinfo:
        validate_response(request, response)
    _assert_reason(excinfo, NOT_MAXIMUM_REASON)


def test_tie_passes() -> None:
    request = _request()
    response = _response({"pick": _answer("b", 0.5, {"a": 0.5, "b": 0.5})})
    assert validate_response(request, response) is None


def test_extra_response_field_rejected() -> None:
    top = _payload()
    top["extra"] = 1
    with pytest.raises(ValidationError):
        DecisionResponse.model_validate(top)
    payload = _payload()
    answers = payload["answers"]
    assert isinstance(answers, dict)
    answer = answers["pick"]
    assert isinstance(answer, dict)
    answer["extra"] = 1
    with pytest.raises(ValidationError):
        DecisionResponse.model_validate(payload)
    with pytest.raises(ValidationError):
        ChoiceAnswer.model_validate(
            {
                "type": "choice",
                "choice": "a",
                "confidence": 0.9,
                "probabilities": {"a": 0.9, "b": 0.1},
                "extra": 1,
            }
        )
    with pytest.raises(ValidationError):
        Usage.model_validate({"input_tokens": 1, "output_tokens": 1, "extra": 1})


def test_option_limit_enforced() -> None:
    at_limit = {f"o{i}": None for i in range(255)}
    assert len(_question(at_limit).criteria) == 255
    with pytest.raises(ValidationError):
        _question({f"o{i}": None for i in range(256)})
    with pytest.raises(ValidationError):
        _question({})


def test_request_model_strict() -> None:
    with pytest.raises(ValidationError):
        DecisionRequest.model_validate(
            {
                "model": "pplx-decider-v1.3",
                "state": "x",
                "questions": {"pick": {"type": "choice", "criteria": {"a": None}}},
                "extra": 1,
            }
        )
    with pytest.raises(ValidationError):
        ChoiceQuestion.model_validate({"type": "noul", "criteria": {"a": None}})
    with pytest.raises(ValidationError):
        _request({})
    with pytest.raises(ValidationError):
        ChoiceQuestion.model_validate({"type": "choice"})
    with pytest.raises(ValidationError):
        ChoiceQuestion.model_validate({"type": "choice", "criteria": {"a": 5}})
    with pytest.raises(ValidationError):
        DecisionRequest(model="pplx-decider-v1.3", state=5, questions={"q": _question()})
