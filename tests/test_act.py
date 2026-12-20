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
DISABLED_PAGE = "disabled_submit_page.html"
DISABLED_REASON = "the control is disabled"
BAD_INDEX_REASON = "the index is outside the page's controls"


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


def test_click_with_only_wanted_is_an_error_before_read(
    page: Page,
    fixture_url: Callable[[str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """click with only a wanted state supplied is an error before the read."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, "About us")
    _forbid_read(monkeypatch)
    result = actions.act(
        page,
        snapshot.fingerprint,
        index,
        "click",
        wanted=True,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "error"
    assert result.reason == CLICK_ARGUMENTS_REASON
    assert not page.url.endswith("#about")


@pytest.mark.parametrize(
    ("kind", "label", "text", "wanted"),
    [
        ("click", "About us", None, None),
        ("set_checked", "Subscribe", None, True),
        ("fill", "City", "Porto", None),
    ],
)
def test_act_stale_when_fingerprint_differs(
    page: Page,
    fixture_url: Callable[[str], str],
    kind: str,
    label: str,
    text: str | None,
    wanted: bool | None,
) -> None:
    """Each kind returns stale on a changed page and leaves the page alone."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    index = _index_of(snapshot, label)
    page.evaluate("document.getElementById('city').disabled = true")
    result = actions.act(
        page,
        snapshot.fingerprint,
        index,
        kind,
        text=text,
        wanted=wanted,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "stale"
    fresh = observe(page)
    subscribe = fresh.controls[_index_of(fresh, "Subscribe")]
    assert subscribe.current_value == "unchecked"
    assert page.input_value("#city") == "Lisbon"
    assert not page.url.endswith("#about")


def test_act_click_disabled_button_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with kind click on a disabled button is not actionable."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    submit = _index_of(snapshot, "Submit")
    result = actions.act(
        page,
        snapshot.fingerprint,
        submit,
        "click",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "not_actionable"
    assert result.reason == DISABLED_REASON


def test_act_fill_disabled_email_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with kind fill on the disabled Email field leaves its value."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "Email"),
        "fill",
        text="open",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "not_actionable"
    assert result.reason == DISABLED_REASON
    assert page.input_value("#email") == "locked"


def test_act_set_checked_disabled_box_is_not_actionable(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with kind set_checked on the disabled box leaves it checked."""
    page.goto(fixture_url(DISABLED_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page,
        snapshot.fingerprint,
        _index_of(snapshot, "Locked option"),
        "set_checked",
        wanted=False,
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "not_actionable"
    assert result.reason == DISABLED_REASON
    fresh = observe(page)
    control = fresh.controls[_index_of(fresh, "Locked option")]
    assert control.current_value == "checked"


def test_act_click_index_at_control_count_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with an index at control_count is bad_index."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page,
        snapshot.fingerprint,
        snapshot.control_count,
        "click",
        timeout_ms=TEST_TIMEOUT_MS,
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX_REASON
    assert not page.url.endswith("#about")


def test_act_click_negative_index_is_bad_index(
    page: Page, fixture_url: Callable[[str], str]
) -> None:
    """act with a negative index is bad_index."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    result = actions.act(
        page, snapshot.fingerprint, -1, "click", timeout_ms=TEST_TIMEOUT_MS
    )
    assert result.status == "bad_index"
    assert result.reason == BAD_INDEX_REASON
    assert not page.url.endswith("#about")


@pytest.mark.parametrize(
    "expected",
    ["error", "stale", "not_actionable", "bad_index"],
)
def test_act_error_paths_never_return_blocked(
    page: Page, fixture_url: Callable[[str], str], expected: str
) -> None:
    """Every refusal path returns its status, never blocked."""
    if expected == "error":
        page.goto(fixture_url(BASIC_PAGE))
        result = actions.act(
            page, "fp", 0, "click", wanted=True, timeout_ms=TEST_TIMEOUT_MS
        )
    elif expected == "stale":
        page.goto(fixture_url(BASIC_PAGE))
        snapshot = observe(page)
        page.evaluate("document.getElementById('city').disabled = true")
        result = actions.act(
            page,
            snapshot.fingerprint,
            _index_of(snapshot, "About us"),
            "click",
            timeout_ms=TEST_TIMEOUT_MS,
        )
    elif expected == "not_actionable":
        page.goto(fixture_url(DISABLED_PAGE))
        snapshot = observe(page)
        result = actions.act(
            page,
            snapshot.fingerprint,
            _index_of(snapshot, "Submit"),
            "click",
            timeout_ms=TEST_TIMEOUT_MS,
        )
    else:
        page.goto(fixture_url(BASIC_PAGE))
        snapshot = observe(page)
        result = actions.act(
            page,
            snapshot.fingerprint,
            snapshot.control_count,
            "click",
            timeout_ms=TEST_TIMEOUT_MS,
        )
    assert result.status == expected
    assert result.status != "blocked"
