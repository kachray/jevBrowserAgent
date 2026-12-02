"""Tests for observe(page) on the basic_page fixture (section 8.1)."""

import re

from typed_browse.browser.observe import observe

BASIC_PAGE = "basic_page.html"
SCHEMA_VERSION = "typedbrowse.snapshot.v0.1-m1"
DOUBLE_WHITESPACE = re.compile(r"\s{2,}")

# Index, control_type, accessible_label, current_value (section 8.1, first table).
FIRST_TABLE = [
    (0, "link", "About us", None),
    (1, "text_input", "City", "Lisbon"),
    (2, "text_input", "Search", "boots"),
    (3, "checkbox", "Subscribe", "unchecked"),
    (4, "checkbox", "Remember me", "checked"),
    (5, "button", "Save", None),
]

# Index, visible_text, input_type, actionable, text_input_allowed (second table).
SECOND_TABLE = [
    (0, "About us", None, True, False),
    (1, None, "text", True, True),
    (2, None, "search", True, True),
    (3, None, "checkbox", True, False),
    (4, None, "checkbox", True, False),
    (5, "Save", None, True, False),
]


def test_b1_top_level_facts(page, fixture_url) -> None:
    """B1: version, url, title, observation_id and control_count."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    assert snapshot.schema_version == SCHEMA_VERSION
    assert snapshot.page.url == page.url
    assert snapshot.page.title == "Basic page"
    assert snapshot.observation_id is None
    assert snapshot.control_count == 6
    assert snapshot.control_count == len(snapshot.controls)


def test_b2_controls_in_document_order(page, fixture_url) -> None:
    """B2: six controls with indexes 0 to 5 in document order."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    assert [control.index for control in snapshot.controls] == [0, 1, 2, 3, 4, 5]


def test_b3_control_type_and_accessible_label(page, fixture_url) -> None:
    """B3: control_type and accessible_label match the first table."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    actual = [
        (control.index, control.control_type, control.accessible_label)
        for control in snapshot.controls
    ]
    expected = [(index, kind, label) for index, kind, label, _ in FIRST_TABLE]
    assert actual == expected


def test_b4_current_value(page, fixture_url) -> None:
    """B4: current_value matches the first table; None for link and button."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    actual = [control.current_value for control in snapshot.controls]
    expected = [row[3] for row in FIRST_TABLE]
    assert actual == expected
    assert snapshot.controls[0].current_value is None
    assert snapshot.controls[5].current_value is None


def test_b5_role_disabled_visible(page, fixture_url) -> None:
    """B5: role is null, disabled false and visible true for all six."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    for control in snapshot.controls:
        assert control.role is None
        assert control.disabled is False
        assert control.visible is True


def test_b6_text_summary_whitespace(page, fixture_url) -> None:
    """B6: text_summary is trimmed, has no double spaces, and is not empty."""
    page.goto(fixture_url(BASIC_PAGE))
    text = observe(page).page.text_summary
    assert text == text.strip()
    assert DOUBLE_WHITESPACE.search(text) is None
    assert text != ""


def test_b11_field_values(page, fixture_url) -> None:
    """B11: visible_text, input_type, actionable and text_input_allowed."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    actual = [
        (control.visible_text, control.input_type, control.actionable,
         control.text_input_allowed)
        for control in snapshot.controls
    ]
    expected = [row[1:] for row in SECOND_TABLE]
    assert actual == expected