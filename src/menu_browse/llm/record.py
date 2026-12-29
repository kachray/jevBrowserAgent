"""Recording wrapper that stores each text helper call in a trace store."""

from __future__ import annotations

import time

from menu_browse.llm.field_text import FieldText, FieldTextError
from menu_browse.store.trace import RecordedCall, TraceStore


class RecordingFieldText:
    """Forwards to the inner helper and records each call, success or failure."""

    def __init__(
        self,
        inner: FieldText,
        store: TraceStore,
        run_id: int,
        *,
        model: str | None,
        prompt_version: str | None,
    ) -> None:
        self._inner = inner
        self._store = store
        self._run_id = run_id
        self._model = model
        self._prompt_version = prompt_version

    def write(self, goal: str, label: str | None) -> str | None:
        request = {"goal": goal, "label": label}
        started = time.perf_counter()
        try:
            text = self._inner.write(goal, label)
        except FieldTextError as error:
            seconds = time.perf_counter() - started
            self._record(
                request, reply=None, seconds=seconds, error=str(error)
            )
            raise
        seconds = time.perf_counter() - started
        self._record(
            request, reply={"text": text}, seconds=seconds, error=None
        )
        return text

    def _record(
        self,
        request: dict[str, object],
        *,
        reply: dict[str, object] | None,
        seconds: float,
        error: str | None,
    ) -> None:
        # seq is assigned by the store; the value here is a placeholder.
        call = RecordedCall(
            seq=0,
            kind="field_text",
            model=self._model,
            prompt_version=self._prompt_version,
            request=request,
            reply=reply,
            status=None,
            seconds=seconds,
            input_tokens=None,
            output_tokens=None,
            error=error,
            retryable=None,
        )
        self._store.record_call(self._run_id, call)
