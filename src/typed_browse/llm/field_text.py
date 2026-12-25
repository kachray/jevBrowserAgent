"""Field text helper interface and reply validation."""

from __future__ import annotations

from typing import Protocol

MAX_TEXT_LENGTH = 2000
INVALID_REPLY_REASON = "the text helper returned invalid text"


class FieldTextError(Exception):
    """A text helper failure. The reason is a fixed string."""


class FieldText(Protocol):
    """Interface for the helper that writes text for one field."""

    def write(self, goal: str, label: str | None) -> str | None: ...


def validate_reply(reply: object) -> str | None:
    """Return the text to type, None for no text, or raise on a bad reply."""
    if reply is None:
        return None
    if not isinstance(reply, str):
        raise FieldTextError(INVALID_REPLY_REASON)
    if reply == "":
        return None
    if len(reply) > MAX_TEXT_LENGTH:
        raise FieldTextError(INVALID_REPLY_REASON)
    return reply
