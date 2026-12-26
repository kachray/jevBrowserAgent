"""HttpJev: one POST per ask, offline through httpx.MockTransport."""

import json

import httpx
import pytest

from typed_browse.jev.client import ENDPOINT, HttpJev, JevClientError
from typed_browse.jev.contract import (
    ChoiceAnswer,
    ChoiceQuestion,
    SystemOneRequest,
    SystemOneResponse,
    Usage,
)

KEY = "test-key"
MARKER = "SECRET_BODY_MARKER"
MODEL = "perplexity-ai/pplx-decider-v1.3"


def _request() -> SystemOneRequest:
    return SystemOneRequest(
        model=MODEL,
        state={"goal": "Find a room", "url": "https://example.test/"},
        questions={
            "operation": ChoiceQuestion(
                type="choice",
                instructions="Pick the next step.",
                criteria={"click": "click it", "done": "met"},
            )
        },
    )


def _body() -> dict[str, object]:
    return {
        "model": MODEL,
        "answers": {
            "operation": {
                "type": "choice",
                "choice": "done",
                "confidence": 1.0,
                "probabilities": {"click": 0.0, "done": 1.0},
            }
        },
        "usage": {"input_tokens": 10, "output_tokens": 2},
    }


def _expected() -> SystemOneResponse:
    return SystemOneResponse(
        model=MODEL,
        answers={
            "operation": ChoiceAnswer(
                type="choice",
                choice="done",
                confidence=1.0,
                probabilities={"click": 0.0, "done": 1.0},
            )
        },
        usage=Usage(input_tokens=10, output_tokens=2),
    )


def _client(handler: httpx.MockTransport) -> HttpJev:
    return HttpJev(KEY, transport=handler)


def test_ask_posts_the_request_with_bearer_auth() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_body())

    request = _request()
    _client(httpx.MockTransport(handle)).ask(request)

    assert len(seen) == 1
    sent = seen[0]
    assert sent.method == "POST"
    assert str(sent.url) == ENDPOINT == "https://integrate.api.nvidia.com/v1/decisions"
    assert sent.headers["Authorization"] == f"Bearer {KEY}"
    assert sent.headers["Content-Type"] == "application/json"
    assert "TypeSafe-Danger-Zone-Long-Context" not in sent.headers
    sent_body = json.loads(sent.content)
    assert isinstance(sent_body["state"], str)
    assert json.loads(sent_body["state"]) == request.state
    assert sent_body == {
        **_request().model_dump(mode="json"),
        "state": sent_body["state"],
    }


def test_ask_returns_the_parsed_response() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_body())

    result = _client(httpx.MockTransport(handle)).ask(_request())

    assert result == _expected()


def test_state_is_sent_as_json_string_with_non_ascii_intact() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_body())

    state = {"goal": "Find São in 東京", "label": "Café"}
    request = SystemOneRequest(
        model=MODEL,
        state=state,
        questions={
            "operation": ChoiceQuestion(
                type="choice",
                instructions="Pick the next step.",
                criteria={"click": "click it", "done": "met"},
            )
        },
    )
    _client(httpx.MockTransport(handle)).ask(request)

    sent_body = json.loads(seen[0].content)
    assert isinstance(sent_body["state"], str)
    assert json.loads(sent_body["state"]) == state
    text = sent_body["state"]
    assert "São" in text
    assert "東京" in text
    assert "Café" in text
    assert "\\u" not in text


def test_string_state_is_sent_unchanged() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_body())

    request = SystemOneRequest(
        model=MODEL,
        state="raw state",
        questions={
            "operation": ChoiceQuestion(
                type="choice",
                instructions="Pick the next step.",
                criteria={"click": "click it", "done": "met"},
            )
        },
    )
    _client(httpx.MockTransport(handle)).ask(request)

    assert json.loads(seen[0].content)["state"] == "raw state"


def test_reply_with_unprefixed_model_is_accepted() -> None:
    body = {**_body(), "model": "pplx-decider-v1.3"}

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=body)

    result = _client(httpx.MockTransport(handle)).ask(_request())

    assert result.model == "pplx-decider-v1.3"
    assert result.answers == _expected().answers
    assert result.usage == _expected().usage


@pytest.mark.parametrize("status", [400, 401, 403, 422, 429, 500, 529])
def test_error_status_raises_without_the_body_or_key(status: int) -> None:
    calls = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status, json={"detail": MARKER})

    with pytest.raises(JevClientError) as excinfo:
        _client(httpx.MockTransport(handle)).ask(_request())

    message = str(excinfo.value)
    assert str(status) in message
    assert MARKER not in message
    assert KEY not in message
    assert MARKER not in repr(excinfo.value)
    assert KEY not in repr(excinfo.value)
    assert calls == 1


def test_redirect_is_not_followed() -> None:
    calls = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(302, headers={"Location": "https://elsewhere.test/"})

    with pytest.raises(JevClientError) as excinfo:
        _client(httpx.MockTransport(handle)).ask(_request())

    assert calls == 1
    assert "302" in str(excinfo.value)


def test_timeout_raises_client_error() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(JevClientError, match="timed out"):
        _client(httpx.MockTransport(handle)).ask(_request())


def test_connection_failure_raises_client_error() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(JevClientError, match="connection failed"):
        _client(httpx.MockTransport(handle)).ask(_request())


def _without(key: str) -> dict[str, object]:
    body = _body()
    del body[key]
    return body


def _nested_extra() -> dict[str, object]:
    body = _body()
    answers = body["answers"]
    assert isinstance(answers, dict)
    operation = answers["operation"]
    assert isinstance(operation, dict)
    operation["extra"] = MARKER
    return body


@pytest.mark.parametrize(
    ("content", "match"),
    [
        (b"not json", "not valid JSON"),
        (b"", "not valid JSON"),
        (json.dumps(_without("answers")).encode(), "expected shape"),
        (json.dumps({**_body(), "extra": MARKER}).encode(), "expected shape"),
        (json.dumps(_nested_extra()).encode(), "expected shape"),
    ],
)
def test_unreadable_reply_raises_client_error(content: bytes, match: str) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=content)

    with pytest.raises(JevClientError, match=match) as excinfo:
        _client(httpx.MockTransport(handle)).ask(_request())

    assert MARKER not in str(excinfo.value)
    assert KEY not in str(excinfo.value)
    assert excinfo.value.__cause__ is None
