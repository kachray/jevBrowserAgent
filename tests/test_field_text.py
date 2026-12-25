import pytest

from typed_browse.llm.fake import EXHAUSTED_REASON, FakeFieldText
from typed_browse.llm.field_text import (
    INVALID_REPLY_REASON,
    MAX_TEXT_LENGTH,
    FieldTextError,
    validate_reply,
)


def test_validate_reply_returns_a_valid_string():
    assert validate_reply("Lisbon") == "Lisbon"


def test_validate_reply_accepts_one_character():
    assert validate_reply("x") == "x"


def test_validate_reply_accepts_2000_characters():
    text = "a" * MAX_TEXT_LENGTH

    assert validate_reply(text) == text


def test_validate_reply_rejects_2001_characters():
    text = "a" * (MAX_TEXT_LENGTH + 1)

    with pytest.raises(FieldTextError) as error:
        validate_reply(text)

    assert str(error.value) == INVALID_REPLY_REASON
    assert text not in str(error.value)


def test_validate_reply_null_returns_none():
    assert validate_reply(None) is None


def test_validate_reply_empty_string_returns_none():
    assert validate_reply("") is None


@pytest.mark.parametrize(
    "reply",
    [42, True, b"Lisbon", ["Lisbon"], {"text": "Lisbon"}],
)
def test_validate_reply_rejects_non_strings(reply):
    with pytest.raises(FieldTextError) as error:
        validate_reply(reply)

    assert str(error.value) == INVALID_REPLY_REASON


def test_fake_returns_scripted_replies_in_order():
    helper = FakeFieldText(["Lisbon", None])

    assert helper.write("book a hotel", "City") == "Lisbon"
    assert helper.write("book a hotel", "City") is None


def test_fake_records_goal_and_label():
    helper = FakeFieldText(["Lisbon"])

    helper.write("book a hotel", "City")

    assert helper.calls == [("book a hotel", "City")]


def test_fake_raises_scripted_error():
    error = FieldTextError("boom")
    helper = FakeFieldText([error])

    with pytest.raises(FieldTextError) as raised:
        helper.write("book a hotel", "City")

    assert raised.value is error


def test_fake_without_reply_raises():
    helper = FakeFieldText([])

    with pytest.raises(FieldTextError) as error:
        helper.write("book a hotel", "City")

    assert str(error.value) == EXHAUSTED_REASON
