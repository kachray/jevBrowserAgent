"""Tests for observe(page) on the basic_page fixture (section 8.1)."""

import hashlib
import json
import re

from typed_browse.browser.observe import observe

BASIC_PAGE = "basic_page.html"
HIDDEN_INPUT_CASE = "hidden_input_page.html"
DISABLED_SUBMIT_PAGE = "disabled_submit_page.html"
INPUT_EDGE_CASES = "input_edge_cases_page.html"
READONLY_INPUT_PAGE = "readonly_input_page.html"
CLICK_EFFECTS_PAGE = "click_effects_page.html"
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

# index, control_type, accessible_label, visible_text, input_type,
# current_value, actionable, text_input_allowed (section 8.5 table).
INPUT_TABLE = [
    (0, "text_input", "Empty", None, "text", "", True, True),
    (1, "text_input", "No type", None, "text", "Plain", True, True),
    (2, "text_input", "Upper case", None, "search", "Mixed", True, True),
    (3, "button", "Send", "Send", "submit", None, True, False),
    (4, "button", None, None, "submit", None, True, False),
]

# index, control_type, accessible_label, input_type, current_value,
# actionable, text_input_allowed
READONLY_TABLE = [
    (0, "text_input", "Notes", "text", "Hello", True, True),
    (1, "text_input", "Account ID", "text", "A-1042", True, False),
    (2, "text_input", "Reference", "text", "R-77", True, False),
    (3, "text_input", "Find", "search", "gloves", True, False),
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


def test_h1_two_controls_in_order(page, fixture_url) -> None:
    """H1: two controls, "Name" at index 0 and "Continue" at index 1."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    snapshot = observe(page)
    assert snapshot.control_count == 2
    assert snapshot.controls[0].accessible_label == "Name"
    assert snapshot.controls[1].accessible_label == "Continue"


def test_h2_no_password_control(page, fixture_url) -> None:
    """H2: no control has input_type "password" or the label "Password"."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    snapshot = observe(page)
    assert all(control.input_type != "password" for control in snapshot.controls)
    assert all(control.accessible_label != "Password" for control in snapshot.controls)


def test_h3_no_hidden_or_file_control(page, fixture_url) -> None:
    """H3: no control has input_type "hidden" or "file"."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    snapshot = observe(page)
    assert all(
        control.input_type not in ("hidden", "file") for control in snapshot.controls
    )


def test_h4_no_hidden_labels(page, fixture_url) -> None:
    """H4: no control has the label "Secret" or "Invisible link"."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Secret" not in labels
    assert "Invisible link" not in labels


def test_h5_indexes_are_zero_and_one(page, fixture_url) -> None:
    """H5: the indexes are exactly 0 and 1, with no gap."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    snapshot = observe(page)
    assert [control.index for control in snapshot.controls] == [0, 1]


def test_h6_sentinels_absent_from_snapshot(page, fixture_url) -> None:
    """H6: the sentinel strings appear nowhere in the snapshot JSON.

    The two page.content assertions are not in the spec; they stop the test
    from passing when the fixture itself has lost its sentinels.
    """
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    dumped = observe(page).model_dump_json()
    assert "sentinel-password" not in dumped
    assert "sentinel-token" not in dumped
    content = page.content()
    assert "sentinel-password" in content
    assert "sentinel-token" in content


def test_h7_continue_button_is_indexed_and_visible(page, fixture_url) -> None:
    """H7: the Continue button below the 3000 px spacer is indexed, visible."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    snapshot = observe(page)
    found = [
        control for control in snapshot.controls
        if control.accessible_label == "Continue"
    ]
    assert len(found) == 1
    assert found[0].visible is True


def test_h8_text_summary_excludes_hidden_text(page, fixture_url) -> None:
    """H8: text_summary omits hidden and sentinel text, and keeps "Continue"."""
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    text = observe(page).page.text_summary
    for absent in ("Secret", "Invisible link", "sentinel-password",
                   "sentinel-token", "Ana"):
        assert absent not in text
    assert "Continue" in text


def test_hidden_ancestor_button_is_not_indexed(page, fixture_url) -> None:
    """A control inside a display: none ancestor is not indexed; the rest are."""
    page.goto(fixture_url(CLICK_EFFECTS_PAGE))
    snapshot = observe(page)
    labels = [control.accessible_label for control in snapshot.controls]
    assert "Hidden ancestor button" not in labels
    assert "Probe submit" in labels
    assert "Covered button" in labels
    assert "Removable button" in labels


def control_named(snapshot, label):
    """Return the single control with the given accessible label."""
    matches = [item for item in snapshot.controls if item.accessible_label == label]
    assert len(matches) == 1
    return matches[0]


def test_d1_four_controls_in_order(page, fixture_url) -> None:
    """D1: four controls in document order, indexes 0 to 3."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    snapshot = observe(page)
    assert snapshot.control_count == 4
    assert [
        (control.index, control.accessible_label) for control in snapshot.controls
    ] == [
        (0, "Email"),
        (1, "Locked option"),
        (2, "Cancel"),
        (3, "Submit"),
    ]


def test_d2_disabled_flags(page, fixture_url) -> None:
    """D2: disabled is true for Email, Locked option and Submit, false Cancel."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    snapshot = observe(page)
    assert control_named(snapshot, "Email").disabled is True
    assert control_named(snapshot, "Locked option").disabled is True
    assert control_named(snapshot, "Submit").disabled is True
    assert control_named(snapshot, "Cancel").disabled is False


def test_d3_actionable_and_text_input_allowed(page, fixture_url) -> None:
    """D3: actionable false for the three disabled controls; Email flag false."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    snapshot = observe(page)
    assert control_named(snapshot, "Email").actionable is False
    assert control_named(snapshot, "Locked option").actionable is False
    assert control_named(snapshot, "Submit").actionable is False
    assert control_named(snapshot, "Email").text_input_allowed is False


def test_d4_disabled_controls_keep_current_value(page, fixture_url) -> None:
    """D4: disabled controls keep current_value "locked" and "checked"."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    snapshot = observe(page)
    assert control_named(snapshot, "Email").current_value == "locked"
    assert control_named(snapshot, "Locked option").current_value == "checked"


def test_d7_visible_text_input_type_and_flags(page, fixture_url) -> None:
    """D7: visible_text, input_type and the flags for all four controls."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    snapshot = observe(page)
    email = control_named(snapshot, "Email")
    locked = control_named(snapshot, "Locked option")
    cancel = control_named(snapshot, "Cancel")
    submit = control_named(snapshot, "Submit")
    assert (email.visible_text, email.input_type) == (None, "text")
    assert (locked.visible_text, locked.input_type) == (None, "checkbox")
    assert (cancel.visible_text, cancel.input_type) == ("Cancel", None)
    assert (submit.visible_text, submit.input_type) == ("Submit", None)
    assert cancel.actionable is True
    assert locked.text_input_allowed is False
    assert cancel.text_input_allowed is False
    assert submit.text_input_allowed is False


def test_i1_five_controls_in_order(page, fixture_url) -> None:
    """I1: five controls with indexes 0 to 4 in document order."""
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    assert snapshot.control_count == 5
    assert [control.index for control in snapshot.controls] == [0, 1, 2, 3, 4]


def test_i2_control_type_and_label(page, fixture_url) -> None:
    """I2: control_type and accessible_label match the table."""
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    actual = [
        (control.control_type, control.accessible_label)
        for control in snapshot.controls
    ]
    assert actual == [(row[1], row[2]) for row in INPUT_TABLE]


def test_i3_input_type(page, fixture_url) -> None:
    """I3: input_type matches the table, including "search" for "SEARCH"."""
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    assert [control.input_type for control in snapshot.controls] == [
        row[4] for row in INPUT_TABLE
    ]


def test_i4_current_value(page, fixture_url) -> None:
    """I4: current_value matches, with "" first and None for both submits."""
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    assert [control.current_value for control in snapshot.controls] == [
        row[5] for row in INPUT_TABLE
    ]
    assert snapshot.controls[0].current_value == ""


def test_i5_visible_text(page, fixture_url) -> None:
    """I5: visible_text matches the table."""
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    assert [control.visible_text for control in snapshot.controls] == [
        row[3] for row in INPUT_TABLE
    ]


def test_i6_actionable_and_text_input_allowed(page, fixture_url) -> None:
    """I6: actionable true for all five; text_input_allowed true first three."""
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    assert [control.actionable for control in snapshot.controls] == [
        row[6] for row in INPUT_TABLE
    ]
    assert [control.text_input_allowed for control in snapshot.controls] == [
        row[7] for row in INPUT_TABLE
    ]


def test_i7_text_summary_excludes_input_values(page, fixture_url) -> None:
    """I7: text_summary omits the input values "Send", "Plain" and "Mixed".

    The non-empty assertion is not in the spec; it stops the test from passing
    on an empty summary.
    """
    page.goto(fixture_url(INPUT_EDGE_CASES))
    text = observe(page).page.text_summary
    assert "Send" not in text
    assert "Plain" not in text
    assert "Mixed" not in text
    assert text != ""


def expected_fingerprint(snapshot):
    """Recompute the fingerprint from the snapshot, independently."""
    facts = [
        [control.control_type, control.accessible_label, control.disabled]
        for control in snapshot.controls
    ]
    text = json.dumps(
        [snapshot.page.url, facts], separators=(",", ":"), ensure_ascii=False
    )
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_b8_fingerprint_format_and_value(page, fixture_url) -> None:
    """B8: sha256: plus 64 lowercase hex digits, equal to the recomputed hash."""
    page.goto(fixture_url(BASIC_PAGE))
    snapshot = observe(page)
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", snapshot.fingerprint)
    assert snapshot.fingerprint == expected_fingerprint(snapshot)


def test_b9_reobserving_unchanged_page_matches(page, fixture_url) -> None:
    """B9: observing the unchanged page twice gives the same fingerprint."""
    page.goto(fixture_url(BASIC_PAGE))
    first = observe(page).fingerprint
    assert observe(page).fingerprint == first


def test_b10_changed_button_text_changes_fingerprint(page, fixture_url) -> None:
    """B10: changing the Save button's text changes the fingerprint."""
    page.goto(fixture_url(BASIC_PAGE))
    before = observe(page).fingerprint
    page.evaluate("document.querySelector('button').textContent = 'Store'")
    assert observe(page).fingerprint != before


def test_d5_enabling_submit_changes_fingerprint(page, fixture_url) -> None:
    """D5: enabling Submit changes the fingerprint and clears its disabled."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    before = observe(page).fingerprint
    page.evaluate("document.querySelector('button[type=submit]').disabled = false")
    after = observe(page)
    assert after.fingerprint != before
    assert control_named(after, "Submit").disabled is False


def test_d6_fingerprint_value(page, fixture_url) -> None:
    """D6: the fingerprint equals the independently recomputed hash."""
    page.goto(fixture_url(DISABLED_SUBMIT_PAGE))
    snapshot = observe(page)
    assert snapshot.fingerprint == expected_fingerprint(snapshot)


def test_i8_fingerprint_format_and_null_label(page, fixture_url) -> None:
    """I8: the fingerprint matches the format and hashes the null label as null.

    The assertion that the last label is None is not in the spec; it shows the
    null-label path is really exercised.
    """
    page.goto(fixture_url(INPUT_EDGE_CASES))
    snapshot = observe(page)
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", snapshot.fingerprint)
    assert snapshot.fingerprint == expected_fingerprint(snapshot)
    assert snapshot.controls[-1].accessible_label is None


def test_r1_readonly_text_input_flags(page, fixture_url) -> None:
    """R1: a read-only text input is not allowed for a fill.

    Not a case in the milestone spec. It pins the decision in section 8 of
    docs/actions-spec.md, which is not implemented yet.
    """
    page.goto(fixture_url(READONLY_INPUT_PAGE))
    snapshot = observe(page)
    assert [control.control_type for control in snapshot.controls] == [
        row[1] for row in READONLY_TABLE
    ]
    assert [control.accessible_label for control in snapshot.controls] == [
        row[2] for row in READONLY_TABLE
    ]
    assert [control.input_type for control in snapshot.controls] == [
        row[3] for row in READONLY_TABLE
    ]
    assert [control.current_value for control in snapshot.controls] == [
        row[4] for row in READONLY_TABLE
    ]
    assert [control.actionable for control in snapshot.controls] == [
        row[5] for row in READONLY_TABLE
    ]
    assert snapshot.controls[0].text_input_allowed is True
    assert snapshot.controls[1].text_input_allowed is False
    assert snapshot.controls[2].text_input_allowed is False
    assert snapshot.controls[3].text_input_allowed is False