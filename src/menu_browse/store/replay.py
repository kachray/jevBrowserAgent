"""Canonical request keys and an ordered replay cursor over recorded calls."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from menu_browse.store.trace import RecordedCall

MISMATCH_REASON = "the replay request did not match the recorded call"
MISSING_REASON = "the replay has no recorded call left"
UNUSED_REASON = "the replay did not use every recorded call"


class ReplayError(Exception):
    """A replay request did not fit the recorded calls."""


def canonical_key(
    kind: str,
    model: str | None,
    prompt_version: str | None,
    request: dict[str, Any],
) -> str:
    """Serialise the request envelope with sorted keys for exact comparison."""
    return json.dumps(
        {
            "kind": kind,
            "model": model,
            "prompt_version": prompt_version,
            "request": request,
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )


class ReplayCursor:
    """Walk recorded calls in order, one request at a time."""

    def __init__(self, calls: Sequence[RecordedCall]) -> None:
        self._calls = list(calls)
        self._position = 0

    def _key(self, call: RecordedCall) -> str:
        return canonical_key(
            call.kind,
            call.model,
            call.prompt_version,
            call.request,
        )

    def take_attempts(self, *, kind: str, key: str) -> list[RecordedCall]:
        """Consume the consecutive recorded attempts for one request."""
        if self._position >= len(self._calls):
            raise ReplayError(MISSING_REASON)
        first = self._calls[self._position]
        if first.kind != kind or self._key(first) != key:
            raise ReplayError(MISMATCH_REASON)
        attempts: list[RecordedCall] = []
        while self._position < len(self._calls):
            call = self._calls[self._position]
            if call.kind != kind or self._key(call) != key:
                break
            attempts.append(call)
            self._position += 1
            if call.retryable is not True:
                break
        return attempts

    def unused(self) -> int:
        return len(self._calls) - self._position
