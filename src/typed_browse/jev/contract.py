"""Pydantic models for the System One request and response contract."""

from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class ChoiceQuestion(BaseModel):
    """One choice question with named options."""

    model_config = ConfigDict(extra="forbid", strict=True)

    type: Literal["choice"]
    instructions: str | None = None
    criteria: dict[str, str | None] = Field(min_length=1, max_length=255)


class SystemOneRequest(BaseModel):
    """One POST /v1/systemone request body."""

    model_config = ConfigDict(extra="forbid", strict=True)

    model: str
    state: str | dict[str, Any] | list[Any]
    questions: dict[str, ChoiceQuestion] = Field(min_length=1)


class ChoiceAnswer(BaseModel):
    """The answer to one choice question."""

    model_config = ConfigDict(extra="forbid", strict=True)

    type: Literal["choice"]
    choice: str
    confidence: float
    probabilities: dict[str, float]


class Usage(BaseModel):
    """Token counts for one request."""

    model_config = ConfigDict(extra="forbid", strict=True)

    input_tokens: int
    output_tokens: int


class SystemOneResponse(BaseModel):
    """One POST /v1/systemone response body."""

    model_config = ConfigDict(extra="forbid", strict=True)

    model: str
    answers: dict[str, ChoiceAnswer] = Field(min_length=1)
    usage: Usage


class JevClient(Protocol):
    """Anything that answers one System One request."""

    def ask(self, request: SystemOneRequest) -> SystemOneResponse: ...
