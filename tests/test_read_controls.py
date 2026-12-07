"""Tests for read_controls: handle N is the live node of control N."""

from typed_browse.browser.observe import read_controls

HIDDEN_INPUT_CASE = "hidden_input_case.html"


def test_handles_align_with_controls(page, fixture_url) -> None:
    """The hidden button and the invisible link are selected and then dropped
    before Continue, so the index skips elements.
    """
    page.goto(fixture_url(HIDDEN_INPUT_CASE))
    handles = []
    try:
        snapshot, handles = read_controls(page)
        assert snapshot.control_count == 2
        assert len(handles) == 2
        assert [c.accessible_label for c in snapshot.controls] == [
            "Name",
            "Continue",
        ]
        assert handles[0].evaluate("el => el.id") == "name"
        assert handles[1].evaluate("el => el.tagName") == "BUTTON"
        assert handles[1].evaluate("el => el.innerText") == "Continue"
    finally:
        for handle in handles:
            handle.dispose()
