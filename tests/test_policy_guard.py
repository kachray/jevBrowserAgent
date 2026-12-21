"""Offline tests for the label blocklist policy wrapper around act."""

import pytest

from typed_browse.actions import ActionResult
from typed_browse.policy import guard
from typed_browse.snapshot import Control, Page, Snapshot

FINGERPRINT = "sha256:" + "0" * 64
DONE = ActionResult(status="done", reason="the click was dispatched")


def _control(
    index: int = 0,
    label: str | None = "Place order",
    control_type: str = "button",
) -> Control:
    return Control(
        index=index,
        control_type=control_type,
        accessible_label=label,
        visible_text=None,
        role=None,
        input_type=None,
        current_value=None,
        disabled=False,
        visible=True,
        actionable=True,
        text_input_allowed=False,
    )


def _snapshot(controls: list[Control]) -> Snapshot:
    return Snapshot(
        page=Page(
            url="https://example.test/",
            title="Example",
            text_summary="",
        ),
        controls=controls,
        fingerprint=FINGERPRINT,
        control_count=len(controls),
    )


class FakeAct:
    def __init__(self, result: ActionResult = DONE):
        self._result = result
        self.calls = []

    def __call__(
        self,
        page,
        fingerprint,
        index,
        kind,
        text=None,
        wanted=None,
        timeout_ms=None,
    ):
        self.calls.append(
            (page, fingerprint, index, kind, text, wanted, timeout_ms)
        )
        return self._result


def _patch(monkeypatch, act):
    monkeypatch.setattr(guard, "act", act)


def test_blocklisted_label_is_blocked(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label="Place order")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, "click", blocklist=["Place order"]
    )

    assert result == ActionResult(
        status="blocked", reason=guard.BLOCKED_REASON
    )
    assert act.calls == []


def test_allowed_label_delegates_to_act(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label="Search")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(page, snapshot, 0, "click", blocklist=[])

    assert result is DONE
    assert len(act.calls) == 1


def test_match_ignores_case_and_extra_whitespace(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label="  plACE   order ")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, "click", blocklist=["Place Order"]
    )

    assert result == ActionResult(
        status="blocked", reason=guard.BLOCKED_REASON
    )
    assert act.calls == []


def test_blocklist_entry_case_and_whitespace_normalized(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label="Checkout")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, "click", blocklist=["  checkout "]
    )

    assert result == ActionResult(
        status="blocked", reason=guard.BLOCKED_REASON
    )
    assert act.calls == []


def test_null_label_delegates_to_act(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label=None)])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, "click", blocklist=["Place order"]
    )

    assert result is DONE
    assert len(act.calls) == 1


def test_index_absent_from_snapshot_delegates_to_act(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(index=1, label="Place order")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, "click", blocklist=["Place order"]
    )

    assert result is DONE
    assert len(act.calls) == 1


def test_arguments_reach_act_unchanged(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(index=0, label="Search")])
    act = FakeAct()
    _patch(monkeypatch, act)

    guard.guarded_act(
        page,
        snapshot,
        0,
        "fill",
        blocklist=[],
        text="Lisbon",
        wanted=True,
        timeout_ms=1234,
    )

    assert act.calls == [
        (page, snapshot.fingerprint, 0, "fill", "Lisbon", True, 1234)
    ]


@pytest.mark.parametrize(
    ("kind", "kwargs"),
    [
        ("fill", {"text": "Lisbon"}),
        ("set_checked", {"wanted": True}),
    ],
)
def test_blocked_for_fill_and_set_checked_too(monkeypatch, kind, kwargs):
    page = object()
    snapshot = _snapshot([_control(label="Place order")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, kind, blocklist=["Place order"], **kwargs
    )

    assert result == ActionResult(
        status="blocked", reason=guard.BLOCKED_REASON
    )
    assert act.calls == []


def test_blocklist_is_required(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label="Search")])
    act = FakeAct()
    _patch(monkeypatch, act)

    with pytest.raises(TypeError):
        guard.guarded_act(page, snapshot, 0, "click")
    with pytest.raises(TypeError):
        guard.guarded_act(page, snapshot, 0, "click", [])
    assert act.calls == []


def test_partial_label_does_not_match(monkeypatch):
    page = object()
    snapshot = _snapshot([_control(label="Place order and pay")])
    act = FakeAct()
    _patch(monkeypatch, act)

    result = guard.guarded_act(
        page, snapshot, 0, "click", blocklist=["Place order"]
    )

    assert result is DONE
    assert len(act.calls) == 1
