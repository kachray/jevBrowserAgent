"""Tests for the act dispatcher over click, set_checked and fill.

Cases C6 and C8 match section 11 of docs/actions-spec.md. The module is
imported rather than the name act, so that before act exists these cases fail
one by one instead of failing collection.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from typed_browse import actions
from typed_browse.browser.observe import observe

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page

    from typed_browse.snapshot import Snapshot

BASIC_PAGE = "basic_page.html"
TEST_TIMEOUT_MS = 1_000
CLICK_ARGUMENTS_REASON = "a click takes no text or wanted state"
UNKNOWN_KIND_REASON = "that action kind is not known"
FILL_ARGUMENTS_REASON = "a fill takes no wanted state"
SET_CHECKED_ARGUMENTS_REASON = "a set_checked takes no text"


def _index_of(snapshot: Snapshot, label: str) -> int:
    """Return the index of the control whose accessible_label equals label."""
    matches = [c for c in snapshot.controls if c.accessible_label == label]
    assert len(matches) == 1, f"expected one {label!r}, found {len(matches)}"
    return matches[0].index


def _forbid_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make any fresh read fail the test."""

    def boom(_page: object) -> tuple[object, list[object]]:
        raise AssertionError("read_controls was called")

    monkeypatch.setattr(actions, "read_controls", boom)


def test_c6_click_with_text_returns_error_before_read(
    page: Page, fixture_url: Callable[[str], str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """C6: click with a text supplied is an error before the fresh read."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "About us")
    _forbid_read(monkeypatch)
    result = actions.act(
        page,
        snapshot.fingerprint,
        index,
        "click",
        text="About us",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "error"
    assert result.reason == CLICK_ARGUMENTS_REASON
    assert "About us" not in result.reason
    assert not page.url.endswith("#about")


def test_c8_fill_then_click_with_text_done_then_error(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """C8: fill with a text is done, then click with that text is an error."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    filled = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "City"),
        "fill",
        text="About us",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert filled.status == "done"
    assert page.input_value("#city") == "About us"
    assert "About us" not in filled.reason
    clicked = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "About us"),
        "click",
        text="About us",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert clicked.status == "error"
    assert "About us" not in clicked.reason
    assert not page.url.endswith("#about")


def test_act_click_dispatches(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with kind click follows the About us link."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "About us"),
        "click",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "done"
    page.wait_for_load_state()
    assert page.url.endswith("#about")


def test_act_set_checked_dispatches(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with kind set_checked checks the Subscribe box."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "Subscribe"),
        "set_checked",
        wanted=True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "done"
    fresh = observe(page)
    control = fresh.controls[_index_of(fresh, "Subscribe")]
    assert control.current_value == "checked"


def test_act_fill_dispatches(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with kind fill puts Porto into the City field."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "City"),
        "fill",
        text="Porto",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "done"
    assert page.input_value("#city") == "Porto"


def test_unknown_kind_returns_error(
    page: Page, fixture_url: Callable[[str], str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unknown kind is an error before the fresh read."""
    page.goto(fixture_url(BASIC_PAGE))
    _forbid_read(monkeypatch)
    result = actions.act(page, "fp", 0, "press", timeout_ms=TEST_TIMEOUT_MS)
    assert result.status == "error"
    assert result.reason == UNKNOWN_KIND_REASON


def test_act_never_returns_blocked(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """No kind returns blocked: each dispatch on the same page is done."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    results = [
        actions.act(
            page,
            snapshot.fingerprint,
            _index_of(snapshot, "City"),
            "fill",
            text="Porto",
            timeout_ms=TEST_TIMEOUT_MS,
        ),
        actions.act(
            page,
            snapshot.fingerprint,
            _index_of(snapshot, "Subscribe"),
            "set_checked",
            wanted=True,
            timeout_ms=TEST_TIMEOUT_MS,
        ),
        actions.act(
            page,
            snapshot.fingerprint,
            _index_of(snapshot, "Save"),
            "click",
            timeout_ms=TEST_TIMEOUT_MS,
        ),
    ]
    assert [r.status for r in results] == ["done", "done", "done"]


def test_fill_with_wanted_is_an_error(
    page: Page, fixture_url: Callable[[str], str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """fill with a wanted state supplied is an error before the fresh read."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "City")
    _forbid_read(monkeypatch)
    result = actions.act(
        page,
        snapshot.fingerprint,
        index,
        "fill",
        text="x",
        wanted=True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "error"
    assert result.reason == FILL_ARGUMENTS_REASON
    assert page.input_value("#city") == "Lisbon"


def test_set_checked_with_text_is_an_error(
    page: Page, fixture_url: Callable[[str], str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """set_checked with a text supplied is an error before the fresh read."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "Subscribe")
    _forbid_read(monkeypatch)
    result = actions.act(
        page,
        snapshot.fingerprint,
        index,
        "set_checked",
        text="x",
        wanted=True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "error"
    assert result.reason == SET_CHECKED_ARGUMENTS_REASON
    fresh = observe(page)
    control = fresh.controls[_index_of(fresh, "Subscribe")]
    assert control.current_value == "unchecked"
