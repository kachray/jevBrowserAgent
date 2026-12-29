"""Replay decider that serves recorded decider calls, or their final failure."""

from __future__ import annotations

from pydantic import ValidationError

from menu_browse.decider.client import SHAPE_REASON, DeciderClientError
from menu_browse.decider.contract import DecisionRequest, DecisionResponse
from menu_browse.store.replay import ReplayCursor, ReplayError, canonical_key


class ReplayDecider:
    """Answers each request from the recorded attempts in the shared cursor."""

    def __init__(self, cursor: ReplayCursor, *, prompt_version: str) -> None:
        self._cursor = cursor
        self._prompt_version = prompt_version

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        key = canonical_key(
            "decider",
            request.model,
            self._prompt_version,
            request.model_dump(mode="json"),
        )
        try:
            attempts = self._cursor.take_attempts(kind="decider", key=key)
        except ReplayError as error:
            raise DeciderClientError(str(error), retryable=False) from error
        final = attempts[-1]
        if final.error is not None:
            # Retries already happened when recorded, so never retry on replay.
            raise DeciderClientError(final.error, retryable=False)
        if final.reply is None:
            raise DeciderClientError(SHAPE_REASON, retryable=False)
        try:
            return DecisionResponse.model_validate(final.reply)
        except ValidationError as error:
            raise DeciderClientError(SHAPE_REASON, retryable=False) from error
