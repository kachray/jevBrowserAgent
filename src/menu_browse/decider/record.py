"""Recording wrapper that stores every decider attempt in a trace store."""

from __future__ import annotations

import re
import time

from menu_browse.decider.client import DeciderClientError
from menu_browse.decider.contract import (
    DeciderClient,
    DecisionRequest,
    DecisionResponse,
)
from menu_browse.store.trace import RecordedCall, TraceStore

_STATUS_PATTERN = re.compile(r"status (\d+)$")


def _status_from(message: str) -> int | None:
    match = _STATUS_PATTERN.search(message)
    return None if match is None else int(match.group(1))


class RecordingDecider:
    """Forwards to the inner client and records each attempt, success or failure."""

    def __init__(
        self,
        inner: DeciderClient,
        store: TraceStore,
        run_id: int,
        *,
        prompt_version: str,
    ) -> None:
        self._inner = inner
        self._store = store
        self._run_id = run_id
        self._prompt_version = prompt_version

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        request_dict = request.model_dump(mode="json")
        started = time.perf_counter()
        try:
            response = self._inner.ask(request)
        except DeciderClientError as error:
            seconds = time.perf_counter() - started
            self._record(
                request,
                request_dict,
                reply=None,
                seconds=seconds,
                input_tokens=None,
                output_tokens=None,
                error=str(error),
                retryable=error.retryable,
            )
            raise
        seconds = time.perf_counter() - started
        reply = response.model_dump(mode="json")
        self._record(
            request,
            request_dict,
            reply=reply,
            seconds=seconds,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            error=None,
            retryable=None,
        )
        return response

    def _record(
        self,
        request: DecisionRequest,
        request_dict: dict[str, object],
        *,
        reply: dict[str, object] | None,
        seconds: float,
        input_tokens: int | None,
        output_tokens: int | None,
        error: str | None,
        retryable: bool | None,
    ) -> None:
        # seq is assigned by the store; the value here is a placeholder.
        call = RecordedCall(
            seq=0,
            kind="decider",
            model=request.model,
            prompt_version=self._prompt_version,
            request=request_dict,
            reply=reply,
            status=None if error is None else _status_from(error),
            seconds=seconds,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            error=error,
            retryable=retryable,
        )
        self._store.record_call(self._run_id, call)
