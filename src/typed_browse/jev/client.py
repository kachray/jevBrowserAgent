"""HTTP client for one decision request."""

import json

import httpx
from pydantic import ValidationError

from typed_browse.jev.contract import SystemOneRequest, SystemOneResponse

ENDPOINT = "https://integrate.api.nvidia.com/v1/decisions"
TIMEOUT_SECONDS = 30

TIMEOUT_REASON = "the request timed out"
CONNECTION_REASON = "the connection failed"
NOT_JSON_REASON = "the reply was not valid JSON"
SHAPE_REASON = "the reply did not match the expected shape"


class JevClientError(Exception):
    """The Jev client could not obtain a response."""


class HttpJev:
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

    def ask(self, request: SystemOneRequest) -> SystemOneResponse:
        """Send one request and parse the reply, or raise JevClientError."""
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
                raise JevClientError(TIMEOUT_REASON) from None
            except httpx.HTTPError:
                raise JevClientError(CONNECTION_REASON) from None

        if response.status_code != 200:
            raise JevClientError(
                f"the request failed with status {response.status_code}"
            )
        try:
            data = response.json()
        except ValueError:
            raise JevClientError(NOT_JSON_REASON) from None
        try:
            return SystemOneResponse.model_validate(data)
        except ValidationError:
            raise JevClientError(SHAPE_REASON) from None
