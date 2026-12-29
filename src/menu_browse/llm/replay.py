"""Replay text helper that serves recorded helper calls."""

from __future__ import annotations

from menu_browse.llm.field_text import INVALID_REPLY_REASON, FieldTextError
from menu_browse.store.replay import ReplayCursor, ReplayError, canonical_key


class ReplayFieldText:
    """Answers each helper call from the recorded attempts in the shared cursor."""

    def __init__(
        self,
        cursor: ReplayCursor,
        *,
        model: str | None,
        prompt_version: str | None,
    ) -> None:
        self._cursor = cursor
        self._model = model
        self._prompt_version = prompt_version

    def write(self, goal: str, label: str | None) -> str | None:
        key = canonical_key(
            "field_text",
            self._model,
            self._prompt_version,
            {"goal": goal, "label": label},
        )
        try:
            attempts = self._cursor.take_attempts(kind="field_text", key=key)
        except ReplayError as error:
            raise FieldTextError(str(error)) from error
        final = attempts[-1]
        if final.error is not None:
            raise FieldTextError(final.error)
        if final.reply is None or "text" not in final.reply:
            raise FieldTextError(INVALID_REPLY_REASON)
        text = final.reply["text"]
        if text is not None and not isinstance(text, str):
            raise FieldTextError(INVALID_REPLY_REASON)
        return text
