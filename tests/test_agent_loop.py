"""Offline tests for the bounded agent loop and its stale handling."""

import pytest
from playwright.sync_api import Error as PlaywrightError

from typed_browse.actions import ActionResult
from typed_browse.agent import loop
from typed_browse.agent.loop import (
    OBSERVE_FAILED_REASON,
    STEP_LIMIT_REASON,
    Decision,
    LoopResult,
    run,
)
from typed_browse.snapshot import Page, Snapshot

STALE = ActionResult(
    status="stale", reason="the page changed since it was observed"
)


def _snapshot(digit: str) -> Snapshot:
    return Snapshot(
        page=Page(url="https://example.test/", title="Example", text_summary=""),
        controls=[],
        fingerprint="sha256:" + digit * 64,
        control_count=0,
    )


class FakeObserve:
    def __init__(self, snapshots, events=None):
        self._snapshots = list(snapshots)
        self.pages = []
        self._events = events if events is not None else []

    def __call__(self, page):
        self.pages.append(page)
        self._events.append("observe")
        return self._snapshots[len(self.pages) - 1]


class FakeDecisionSource:
    def __init__(self, decisions, events=None):
        self._decisions = list(decisions)
        self.snapshots = []
        self.calls = 0
        self._events = events if events is not None else []

    def choose(self, snapshot):
        self.snapshots.append(snapshot)
        self._events.append("choose")
        decision = self._decisions[self.calls]
        self.calls += 1
        return decision


class FakeAct:
    def __init__(self, results, events=None):
        self._results = list(results)
        self.calls = []
        self._events = events if events is not None else []

    def __call__(self, page, fingerprint, index, kind, text=None, wanted=None):
        self.calls.append((page, fingerprint, index, kind, text, wanted))
        self._events.append("act")
        return self._results[len(self.calls) - 1]


class RaisingObserve:
    def __init__(self):
        self.pages = []

    def __call__(self, page):
        self.pages.append(page)
        raise PlaywrightError("boom")


def _patch(monkeypatch, observe, act):
    monkeypatch.setattr(loop, "observe", observe)
    monkeypatch.setattr(loop, "act", act)


def test_one_decision_one_act_per_step_done(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot])
    decision = Decision(kind="fill", index=1, text="Lisbon")
    source = FakeDecisionSource([decision])
    act = FakeAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5)

    assert observe.pages == [page]
    assert source.calls == 1
    assert source.snapshots == [snapshot]
    assert act.calls == [
        (page, snapshot.fingerprint, 1, "fill", "Lisbon", None)
    ]
    assert result == LoopResult(
        state="done", steps=1, reason="the text was filled"
    )


def test_stale_reobserves_and_drops_decision(monkeypatch):
    page = object()
    first = _snapshot("1")
    second = _snapshot("2")
    observe = FakeObserve([first, second])
    first_decision = Decision(kind="click", index=0)
    second_decision = Decision(kind="set_checked", index=3, wanted=True)
    source = FakeDecisionSource([first_decision, second_decision])
    act = FakeAct(
        [STALE, ActionResult(status="done", reason="the box was set")]
    )
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5)

    assert observe.pages == [page, page]
    assert source.calls == 2
    assert len(act.calls) == 2
    assert act.calls[0] == (
        page, first.fingerprint, 0, "click", None, None
    )
    assert act.calls[1] == (
        page, second.fingerprint, 3, "set_checked", None, True
    )
    assert result == LoopResult(
        state="done", steps=2, reason="the box was set"
    )


def test_stale_never_acts_twice_for_one_decision(monkeypatch):
    page = object()
    snapshots = [_snapshot("1"), _snapshot("2"), _snapshot("3")]
    observe = FakeObserve(snapshots)
    decisions = [
        Decision(kind="click", index=0),
        Decision(kind="click", index=1),
        Decision(kind="click", index=2),
    ]
    source = FakeDecisionSource(decisions)
    act = FakeAct([STALE, STALE, STALE])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=3)

    assert len(act.calls) == 3
    assert source.calls == 3
    assert len(observe.pages) == 3
    assert source.snapshots == snapshots
    assert len({s.fingerprint for s in source.snapshots}) == 3
    for index, call in enumerate(act.calls):
        assert call[1] == snapshots[index].fingerprint
    assert result == LoopResult(
        state="blocked", steps=3, reason=STEP_LIMIT_REASON
    )


def test_stale_counts_toward_max_steps(monkeypatch):
    page = object()
    snapshots = [_snapshot("1"), _snapshot("2"), _snapshot("3")]
    observe = FakeObserve(snapshots)
    decisions = [Decision(kind="click", index=0) for _ in range(3)]
    source = FakeDecisionSource(decisions)
    act = FakeAct([STALE, STALE, STALE])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=3)

    assert result == LoopResult(
        state="blocked", steps=3, reason=STEP_LIMIT_REASON
    )
    assert len(observe.pages) == 3
    assert len(act.calls) == 3


def test_max_steps_zero_returns_blocked(monkeypatch):
    page = object()
    observe = FakeObserve([])
    source = FakeDecisionSource([])
    act = FakeAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=0)

    assert result == LoopResult(
        state="blocked", steps=0, reason=STEP_LIMIT_REASON
    )
    assert observe.pages == []
    assert source.calls == 0
    assert act.calls == []


def test_done_result_returns_done(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("0")])
    source = FakeDecisionSource([Decision(kind="click", index=0)])
    act = FakeAct(
        [ActionResult(status="done", reason="the click was dispatched")]
    )
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5)

    assert result == LoopResult(
        state="done", steps=1, reason="the click was dispatched"
    )
    assert len(observe.pages) == 1


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        ("not_actionable", "the control is disabled"),
        ("bad_index", "the index is outside the page's controls"),
        ("error", "the click failed"),
    ],
)
def test_other_results_end_as_error(monkeypatch, status, reason):
    page = object()
    observe = FakeObserve([_snapshot("0")])
    source = FakeDecisionSource([Decision(kind="click", index=0)])
    act = FakeAct([ActionResult(status=status, reason=reason)])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5)

    assert isinstance(result, LoopResult)
    assert result == LoopResult(state="error", steps=1, reason=reason)
    assert len(observe.pages) == 1
    assert len(act.calls) == 1


def test_observe_failure_returns_error(monkeypatch):
    page = object()
    observe = RaisingObserve()
    source = FakeDecisionSource([])
    act = FakeAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5)

    assert result == LoopResult(
        state="error", steps=1, reason=OBSERVE_FAILED_REASON
    )
    assert observe.pages == [page]
    assert source.calls == 0
    assert act.calls == []


def test_choose_called_once_per_step(monkeypatch):
    page = object()
    events = []
    observe = FakeObserve([_snapshot("1"), _snapshot("2")], events)
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="click", index=1)],
        events,
    )
    act = FakeAct(
        [STALE, ActionResult(status="done", reason="the click was dispatched")],
        events,
    )
    _patch(monkeypatch, observe, act)

    run(page, source, max_steps=5)

    assert source.calls == 2
    assert events == [
        "observe",
        "choose",
        "act",
        "observe",
        "choose",
        "act",
    ]
