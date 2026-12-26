"""HTTP client for one decision request."""

import json

import httpx
from pydantic import ValidationError

from menu_browse.decider.contract import DecisionRequest, DecisionResponse

ENDPOINT = "https://integrate.api.nvidia.com/v1/decisions"
TIMEOUT_SECONDS = 30

TIMEOUT_REASON = "the request timed out"
CONNECTION_REASON = "the connection failed"
NOT_JSON_REASON = "the reply was not valid JSON"
SHAPE_REASON = "the reply did not match the expected shape"

RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})


class DeciderClientError(Exception):
    """The decider client could not obtain a response."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class HttpDecider:
    """One POST /v1/decisions per ask. No retry, no redirects."""

    def __init__(
        self,
        api_key: str,
        *,
        timeout: float = TIMEOUT_SECONDS,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._timeout = timeout
        self._transport = transport

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        """Send one request and parse the reply, or raise DeciderClientError."""
        body = request.model_dump(mode="json")
        if not isinstance(body["state"], str):
            # NVIDIA documents state as a string only.
            body["state"] = json.dumps(body["state"], ensure_ascii=False)
        with httpx.Client(
            timeout=self._timeout,
            transport=self._transport,
            follow_redirects=False,
        ) as client:
            try:
                response = client.post(
                    ENDPOINT,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json=body,
                )
            except httpx.TimeoutException:
                raise DeciderClientError(TIMEOUT_REASON, retryable=True) from None
            except httpx.HTTPError:
                raise DeciderClientError(CONNECTION_REASON) from None

        if response.status_code != 200:
            raise DeciderClientError(
                f"the request failed with status {response.status_code}",
                retryable=response.status_code in RETRYABLE_STATUSES,
            )
        try:
            data = response.json()
        except ValueError:
            raise DeciderClientError(NOT_JSON_REASON) from None
        try:
            return DecisionResponse.model_validate(data)
        except ValidationError:
            raise DeciderClientError(SHAPE_REASON) from None
