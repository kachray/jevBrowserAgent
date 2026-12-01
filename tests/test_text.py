"""Tests for normalize_whitespace in src/typed_browse/browser/text.py."""

from typed_browse.browser.text import normalize_whitespace

TAB = chr(9)
NEWLINE = chr(10)
CARRIAGE_RETURN = chr(13)
NBSP = chr(160)


def test_runs_of_spaces_collapse_to_one_space() -> None:
    """Runs of ordinary spaces collapse to a single space."""
    assert normalize_whitespace("a    b  c") == "a b c"


def test_newline_tab_and_carriage_return_collapse_to_space() -> None:
    """A newline, a tab and a carriage return each become one space."""
    assert normalize_whitespace(f"a{NEWLINE}b") == "a b"
    assert normalize_whitespace(f"a{TAB}b") == "a b"
    assert normalize_whitespace(f"a{CARRIAGE_RETURN}b") == "a b"
    assert normalize_whitespace(f"a {NEWLINE} b") == "a b"
    assert normalize_whitespace(f"a{TAB}{NEWLINE}{CARRIAGE_RETURN}b") == "a b"


def test_leading_and_trailing_whitespace_is_removed() -> None:
    """Leading and trailing whitespace does not survive."""
    assert normalize_whitespace("  padded text  ") == "padded text"
    assert normalize_whitespace(f"{NEWLINE}{TAB} text {TAB}{NEWLINE}") == "text"


def test_non_breaking_space_collapses_to_a_space() -> None:
    """A non-breaking space counts as whitespace between words."""
    assert normalize_whitespace(f"a{NBSP}b") == "a b"
    assert normalize_whitespace(f"a{NBSP} {NBSP}b") == "a b"
    assert normalize_whitespace(f"a  {NBSP}{NBSP}   b") == "a b"


def test_leading_and_trailing_non_breaking_spaces_are_removed() -> None:
    """Leading and trailing non-breaking spaces are trimmed."""
    assert normalize_whitespace(f"{NBSP}text{NBSP}") == "text"


def test_empty_string_returns_empty_string() -> None:
    """The empty string stays the empty string."""
    assert normalize_whitespace("") == ""


def test_whitespace_only_returns_empty_string_not_none() -> None:
    """Whitespace-only input yields the empty string, never None."""
    result = normalize_whitespace(f" {TAB}{NEWLINE}{CARRIAGE_RETURN}{NBSP} ")
    assert result == ""
    assert isinstance(result, str)


def test_already_normalized_text_is_unchanged() -> None:
    """Text with single spaces and no edges is returned as is."""
    text = "the quick brown fox"
    assert normalize_whitespace(text) == text


def test_applying_twice_matches_applying_once() -> None:
    """The function is idempotent."""
    raw = f"  one{TAB}{TAB}two {NEWLINE} three {NBSP} four  "
    once = normalize_whitespace(raw)
    assert normalize_whitespace(once) == once


def test_non_whitespace_characters_are_left_alone() -> None:
    """Letters, accents and punctuation pass through untouched."""
    assert normalize_whitespace("Café, déjà vu!") == "Café, déjà vu!"
    assert normalize_whitespace("  Café -- ok?  ") == "Café -- ok?"


def test_basic_page_paragraph_normalizes_to_single_spaced_words() -> None:
    """The basic_page paragraph's irregular spacing and break collapse."""
    raw = f"Welcome    to the{NEWLINE}   basic page."
    assert normalize_whitespace(raw) == "Welcome to the basic page."