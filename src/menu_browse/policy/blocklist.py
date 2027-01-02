"""Shared label blocklist and its word-sequence matcher."""

from __future__ import annotations

import re
from collections.abc import Collection

BLOCKLIST = (
    "pay",
    "payment",
    "buy",
    "purchase",
    "place order",
    "place your order",
    "order now",
    "checkout",
    "add to cart",
    "confirm booking",
    "book now",
    "reserve",
)

_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))
_WORD = re.compile(r"[^\W_]+")


def _clean(text: str) -> str:
    return text.translate(_ZERO_WIDTH).casefold()


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(_WORD.findall(_clean(text)))


def _contains(tokens: tuple[str, ...], wanted: tuple[str, ...]) -> bool:
    if not wanted or len(wanted) > len(tokens):
        return False
    size = len(wanted)
    return any(
        tokens[start : start + size] == wanted
        for start in range(len(tokens) - size + 1)
    )


def is_blocked(label: str | None, blocklist: Collection[str]) -> bool:
    """Return True when label matches a blocklist entry under the shared rules."""
    if label is None:
        return False
    tokens = _tokens(label)
    entries = [_tokens(entry) for entry in blocklist]
    if any(_contains(tokens, entry) for entry in entries):
        return True
    whole = " ".join(_clean(label).split())
    return whole == "check out" and ("checkout",) in entries
