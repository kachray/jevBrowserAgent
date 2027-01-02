"""URL allowlist matcher: exact scheme, host and port only."""

from __future__ import annotations

from collections.abc import Collection
from urllib.parse import urlsplit

URL_BLOCKED_REASON = "the URL is not on the allowlist"

_DEFAULT_PORTS = {"http": 80, "https": 443}

Allowlist = Collection[tuple[str, str, int | None]]


def is_allowed(url: str, allowlist: Allowlist) -> bool:
    """Return True when url is http(s) and matches one allowlist entry exactly."""
    if not isinstance(url, str) or not url:
        return False
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    scheme = parts.scheme
    if scheme not in _DEFAULT_PORTS:
        return False
    netloc = parts.netloc
    if not netloc or "@" in netloc or netloc.endswith(":"):
        return False
    host = parts.hostname
    if not host or host.endswith("."):
        return False
    effective_port = port if port is not None else _DEFAULT_PORTS[scheme]
    for entry_scheme, entry_host, entry_port in allowlist:
        if entry_scheme.lower() != scheme:
            continue
        if entry_host.lower() != host:
            continue
        wanted_port = entry_port if entry_port is not None else _DEFAULT_PORTS[scheme]
        if effective_port == wanted_port:
            return True
    return False
