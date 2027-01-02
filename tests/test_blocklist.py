"""Offline tests for the shared label blocklist matcher."""

import pytest

from menu_browse.policy.blocklist import BLOCKLIST, is_blocked

ALL_ENTRIES = (
    "pay",
    "payment",
    "buy",
    "purchase",
    "place order",
    "place your order",
    "order now",
    "checkout",
    "add to cart",
    "confirm booking",
    "book now",
    "reserve",
)


def test_shared_blocklist_has_the_required_entries():
    assert BLOCKLIST == ALL_ENTRIES


@pytest.mark.parametrize(
    "label",
    [
        "Pay",
        "Pay now",
        "Payment",
        "Pay-now",
        "Pay now!",
        "pay online",
        "Buy",
        "Buy tickets",
        "Purchase",
        "Place order",
        "Place your order",
        "Order now",
        "Checkout",
        "Check out",
        "  Check   out  ",
        "Add to cart",
        "Add-to-cart",
        "Confirm booking",
        "Book now",
        "Reserve",
        "Reserve a room",
        "Pa\u200by",
        "Pay\u200b now",
        "Place\u200b order",
        "Pay, now",
        "pay/now",
        "place.order",
        "(Pay)",
    ],
)
def test_listed_words_and_sequences_blocked(label):
    assert is_blocked(label, BLOCKLIST) is True


@pytest.mark.parametrize(
    "label",
    [
        "Display",
        "Border",
        "Check-out",
        "Check-out date",
        "Check out date",
        "Check availability",
        "Check in",
        "Repay",
        "Prepay",
        "Buyer",
        "Checkouts",
        "Search",
        "Rooms",
        "",
    ],
)
def test_other_labels_allowed(label):
    assert is_blocked(label, BLOCKLIST) is False


def test_none_label_is_not_blocked():
    assert is_blocked(None, BLOCKLIST) is False


def test_custom_entries_use_the_same_rules():
    assert is_blocked("Go back now", ("back now",)) is True
    assert is_blocked("Go back now please", ("back now",)) is True
    assert is_blocked("Go back", ("back now",)) is False


def test_check_out_only_blocks_whole_label():
    assert is_blocked("Check out", BLOCKLIST) is True
    assert is_blocked("Check-out", BLOCKLIST) is False
    assert is_blocked("Check out date", BLOCKLIST) is False
    assert is_blocked("Please check out", BLOCKLIST) is False
