"""Whitespace normalization for page and control text.

Collapses every run of whitespace into one space and trims the ends, per rule 7 of
section 5 in docs/snapshot-spec-milestone1.md, with the 2026-11-30 owner decision
that a non-breaking space counts as whitespace.
"""


def normalize_whitespace(text: str) -> str:
    """Return ``text`` with whitespace runs collapsed and the ends trimmed."""
    return " ".join(text.split())