"""Offline tests for the URL allowlist matcher."""

import pytest

from menu_browse.policy.urls import URL_BLOCKED_REASON, is_allowed

ALLOW = (("https", "hotel.test", None),)


def test_blocked_reason_text():
    assert URL_BLOCKED_REASON == "the URL is not on the allowlist"


@pytest.mark.parametrize(
    "url",
    [
        "https://hotel.test/",
        "https://hotel.test",
        "https://hotel.test/rooms?checkin=1#top",
        "https://HOTEL.TEST/rooms",
        "https://Hotel.Test/",
        "https://hotel.test:443/rooms",
    ],
)
def test_exact_host_and_default_port_allowed(url):
    assert is_allowed(url, ALLOW) is True


@pytest.mark.parametrize(
    "url",
    [
        "https://hotel.test.evil/",
        "https://evil.hotel.test/",
        "https://xhotel.test/",
        "https://hotel.tes/",
        "https://hotel.test./",
        "https://hotel.test../",
        "https://hotel.test:8443/",
        "https://hotel.test:80/",
        "https://hotel.test:444/",
    ],
)
def test_look_alike_hosts_and_other_ports_rejected(url):
    assert is_allowed(url, ALLOW) is False


@pytest.mark.parametrize(
    "url",
    [
        "http://hotel.test/",
        "http://hotel.test:443/",
        "file:///etc/passwd",
        "file://hotel.test/etc/passwd",
        "ftp://hotel.test/",
        "javascript:alert(1)",
        "data:text/html,hi",
        "about:blank",
        "",
        "hotel.test",
    ],
)
def test_other_schemes_rejected(url):
    assert is_allowed(url, ALLOW) is False


@pytest.mark.parametrize(
    "url",
    [
        "https://user@hotel.test/",
        "https://user:pass@hotel.test/",
        "https://hotel.test@evil.test/",
        "https://@hotel.test/",
        "https://user@hotel.test:443/",
    ],
)
def test_userinfo_rejected(url):
    assert is_allowed(url, ALLOW) is False


@pytest.mark.parametrize(
    "url",
    [
        "https://hotel.test:abc/",
        "https://hotel.test:99999/",
        "https://hotel.test:/",
        "https:///path",
        "https://",
        "https://hotel.test:443:443/",
    ],
)
def test_malformed_urls_rejected(url):
    assert is_allowed(url, ALLOW) is False


def test_empty_allowlist_rejects_everything():
    assert is_allowed("https://hotel.test/", ()) is False


def test_explicit_port_entry_needs_that_port():
    allow = (("https", "hotel.test", 8443),)
    assert is_allowed("https://hotel.test:8443/", allow) is True
    assert is_allowed("https://hotel.test/", allow) is False
    assert is_allowed("https://hotel.test:443/", allow) is False


def test_http_entry_allows_default_http_port_only():
    allow = (("http", "hotel.test", None),)
    assert is_allowed("http://hotel.test/", allow) is True
    assert is_allowed("http://hotel.test:80/", allow) is True
    assert is_allowed("http://hotel.test:8080/", allow) is False
    assert is_allowed("https://hotel.test/", allow) is False


def test_any_matching_entry_allows():
    allow = (
        ("https", "other.test", None),
        ("https", "hotel.test", None),
    )
    assert is_allowed("https://hotel.test/", allow) is True
    assert is_allowed("https://other.test/", allow) is True
    assert is_allowed("https://third.test/", allow) is False
