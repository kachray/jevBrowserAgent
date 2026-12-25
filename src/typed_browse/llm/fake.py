"""Scripted fake text helper for offline tests."""

from __future__ import annotations

from collections.abc import Sequence

from typed_browse.llm.field_text import FieldTextError

EXHAUSTED_REASON = "the fake text helper has no scripted reply"


class FakeFieldText:
    """Text helper that returns scripted replies in order."""

    def __init__(self, replies: Sequence[object]) -> None:
        self._replies = list(replies)
        self.calls: list[tuple[str, str | None]] = []

    def write(self, goal: str, label: str | None) -> str | None:
        self.calls.append((goal, label))
        if not self._replies:
            raise FieldTextError(EXHAUSTED_REASON)
        reply = self._replies.pop(0)
        if isinstance(reply, FieldTextError):
            raise reply
        return reply  # type: ignore[return-value]
