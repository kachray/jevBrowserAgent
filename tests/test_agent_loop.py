"""Offline tests for the bounded agent loop and its stale handling."""

import pytest
from playwright.sync_api import Error as PlaywrightError

from menu_browse.actions import ActionResult
from menu_browse.agent import loop
from menu_browse.agent.loop import (
    EMPTY_TEXT_REASON,
    HELPER_ERROR_REASON,
    OBSERVE_FAILED_REASON,
    SOURCE_BLOCKED_REASON,
    STEP_LIMIT_REASON,
    Decision,
    DecisionError,
    LoopResult,
)
from menu_browse.llm.fake import FakeFieldText
from menu_browse.llm.field_text import INVALID_REPLY_REASON, FieldTextError
from menu_browse.policy import guard
from menu_browse.policy.guard import BLOCKED_REASON
from menu_browse.policy.urls import URL_BLOCKED_REASON
from menu_browse.snapshot import Control, Page, Snapshot

ALLOWLIST = (("https", "example.test", None),)
HOTEL_ALLOWLIST = (("https", "hotel.test", None),)
OFF_LIST_URL = "https://off-list.test/"
STALE = ActionResult(
    status="stale", reason="the page changed since it was observed"
)
BLOCKED = ActionResult(status="blocked", reason=BLOCKED_REASON)
SOURCE_DONE = "the source suggested done"
INERT = "the page did not change after repeated actions"
ACTED = ActionResult(status="done", reason="the click was dispatched")
CLICK = Decision(kind="click", index=0)
FINISH = Decision(kind="done", index=0)


def run(*args, **kwargs):
    kwargs.setdefault("max_inert_steps", 100)
    kwargs.setdefault("allowlist", ALLOWLIST)
    return loop.run(*args, **kwargs)


def _snapshot(digit: str) -> Snapshot:
    return Snapshot(
        page=Page(url="https://example.test/", title="Example", text_summary=""),
        controls=[],
        fingerprint="sha256:" + digit * 64,
        control_count=0,
    )


def _control(
    index: int = 0,
    label: str | None = "Place order",
    control_type: str = "button",
    text_input_allowed: bool = False,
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
        text_input_allowed=text_input_allowed,
    )


def _snapshot_with(controls: list[Control]) -> Snapshot:
    return Snapshot(
        page=Page(url="https://example.test/", title="Example", text_summary=""),
        controls=controls,
        fingerprint="sha256:" + "0" * 64,
        control_count=len(controls),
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
    goal = "book a hotel"

    def __init__(self, decisions, events=None):
        self._decisions = list(decisions)
        self.snapshots = []
        self.histories = []
        self.calls = 0
        self._events = events if events is not None else []

    def choose(self, snapshot, history=()):
        self.snapshots.append(snapshot)
        self.histories.append([entry.model_dump() for entry in history])
        self._events.append("choose")
        decision = self._decisions[self.calls]
        self.calls += 1
        return decision


class FakeGuardedAct:
    def __init__(self, results, events=None):
        self._results = list(results)
        self.calls = []
        self.allowlists = []
        self._events = events if events is not None else []

    def __call__(
        self,
        page,
        snapshot,
        index,
        kind,
        *,
        blocklist,
        allowlist,
        text=None,
        wanted=None,
    ):
        self.calls.append(
            (page, snapshot, index, kind, tuple(blocklist), text, wanted)
        )
        self.allowlists.append(tuple(allowlist))
        self._events.append("act")
        return self._results[len(self.calls) - 1]


class FakeGuardAct:
    def __init__(self, result: ActionResult = None):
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


class RaisingObserve:
    def __init__(self):
        self.pages = []

    def __call__(self, page):
        self.pages.append(page)
        raise PlaywrightError("boom")


class RaisingDecisionSource:
    def __init__(self, error):
        self._error = error
        self.calls = 0

    def choose(self, snapshot, history=()):
        self.calls += 1
        raise self._error


def _patch(monkeypatch, observe, guarded_act):
    monkeypatch.setattr(loop, "observe", observe)
    monkeypatch.setattr(loop, "guarded_act", guarded_act)


def test_one_decision_one_act_per_step_done(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot, _snapshot("1")])
    decision = Decision(kind="fill", index=1, text="Lisbon")
    source = FakeDecisionSource([decision, Decision(kind="done", index=0)])
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert observe.pages == [page, page]
    assert source.calls == 2
    assert source.snapshots[0] == snapshot
    assert act.calls == [
        (page, snapshot, 1, "fill", (), "Lisbon", None)
    ]
    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)


def test_stale_reobserves_and_drops_decision(monkeypatch):
    page = object()
    first = _snapshot("1")
    second = _snapshot("2")
    observe = FakeObserve([first, second, _snapshot("3")])
    first_decision = Decision(kind="click", index=0)
    second_decision = Decision(kind="set_checked", index=3, wanted=True)
    source = FakeDecisionSource(
        [first_decision, second_decision, Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [STALE, ActionResult(status="done", reason="the box was set")]
    )
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert observe.pages == [page, page, page]
    assert source.calls == 3
    assert len(act.calls) == 2
    assert act.calls[0] == (page, first, 0, "click", (), None, None)
    assert act.calls[1] == (
        page, second, 3, "set_checked", (), None, True
    )
    assert result == LoopResult(state="done", steps=3, reason=SOURCE_DONE)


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
    act = FakeGuardedAct([STALE, STALE, STALE])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=3, blocklist=())

    assert len(act.calls) == 3
    assert source.calls == 3
    assert len(observe.pages) == 3
    assert source.snapshots == snapshots
    assert len({s.fingerprint for s in source.snapshots}) == 3
    for index, call in enumerate(act.calls):
        assert call[1] == snapshots[index]
        assert call[1].fingerprint == snapshots[index].fingerprint
    assert result == LoopResult(
        state="blocked", steps=3, reason=STEP_LIMIT_REASON
    )


def test_stale_counts_toward_max_steps(monkeypatch):
    page = object()
    snapshots = [_snapshot("1"), _snapshot("2"), _snapshot("3")]
    observe = FakeObserve(snapshots)
    decisions = [Decision(kind="click", index=0) for _ in range(3)]
    source = FakeDecisionSource(decisions)
    act = FakeGuardedAct([STALE, STALE, STALE])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=3, blocklist=())

    assert result == LoopResult(
        state="blocked", steps=3, reason=STEP_LIMIT_REASON
    )
    assert len(observe.pages) == 3
    assert len(act.calls) == 3


def test_max_steps_zero_returns_blocked(monkeypatch):
    page = object()
    observe = FakeObserve([])
    source = FakeDecisionSource([])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=0, blocklist=())

    assert result == LoopResult(
        state="blocked", steps=0, reason=STEP_LIMIT_REASON
    )
    assert observe.pages == []
    assert source.calls == 0
    assert act.calls == []


def test_done_suggestion_after_done_act_returns_done(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("0"), _snapshot("1")])
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the click was dispatched")]
    )
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)
    assert len(observe.pages) == 2
    assert len(act.calls) == 1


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
    act = FakeGuardedAct([ActionResult(status=status, reason=reason)])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert isinstance(result, LoopResult)
    assert result == LoopResult(state="error", steps=1, reason=reason)
    assert len(observe.pages) == 1
    assert len(act.calls) == 1


def test_observe_failure_returns_error(monkeypatch):
    page = object()
    observe = RaisingObserve()
    source = FakeDecisionSource([])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert result == LoopResult(
        state="error", steps=1, reason=OBSERVE_FAILED_REASON
    )
    assert observe.pages == [page]
    assert source.calls == 0
    assert act.calls == []


def test_choose_called_once_per_step(monkeypatch):
    page = object()
    events = []
    observe = FakeObserve(
        [_snapshot("1"), _snapshot("2"), _snapshot("3")], events
    )
    source = FakeDecisionSource(
        [
            Decision(kind="click", index=0),
            Decision(kind="click", index=1),
            Decision(kind="done", index=0),
        ],
        events,
    )
    act = FakeGuardedAct(
        [STALE, ActionResult(status="done", reason="the click was dispatched")],
        events,
    )
    _patch(monkeypatch, observe, act)

    run(page, source, max_steps=5, blocklist=())

    assert source.calls == 3
    assert events == [
        "observe",
        "choose",
        "act",
        "observe",
        "choose",
        "act",
        "observe",
        "choose",
    ]


def test_blocked_result_returns_blocked_with_wrapper_reason(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot, _snapshot("1")])
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="click", index=0)]
    )
    act = FakeGuardedAct([BLOCKED])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=("Place order",))

    assert result == LoopResult(
        state="blocked", steps=1, reason=BLOCKED_REASON
    )
    assert observe.pages == [page]
    assert source.calls == 1
    assert len(act.calls) == 1


def test_blocklist_reaches_wrapper_unchanged(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot, _snapshot("1")])
    decision = Decision(kind="fill", index=2, text="Lisbon", wanted=True)
    source = FakeDecisionSource([decision, Decision(kind="done", index=0)])
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)
    blocklist = ["Place order", "Checkout"]

    result = run(page, source, max_steps=5, blocklist=blocklist)

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)
    assert act.calls == [
        (page, snapshot, 2, "fill", ("Place order", "Checkout"), "Lisbon", True)
    ]
    assert act.calls[0][4] == tuple(blocklist)


def test_allowlist_reaches_wrapper_unchanged(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([Decision(kind="click", index=0)])
    act = FakeGuardedAct([BLOCKED])
    _patch(monkeypatch, observe, act)
    allowlist = [("https", "example.test", 8443)]

    result = run(
        page, source, max_steps=5, blocklist=(), allowlist=allowlist
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=BLOCKED_REASON
    )
    assert act.allowlists == [(("https", "example.test", 8443),)]


def test_allowlist_is_required(monkeypatch):
    page = object()
    observe = FakeObserve([])
    source = FakeDecisionSource([])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    with pytest.raises(TypeError):
        loop.run(page, source, max_steps=1, blocklist=(), max_inert_steps=1)
    with pytest.raises(TypeError):
        loop.run(page, source, 1, (), ())
    assert observe.pages == []
    assert source.calls == 0
    assert act.calls == []


def test_blocked_ends_run_before_step_bound(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("0"), _snapshot("1")])
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="click", index=0)]
    )
    act = FakeGuardedAct([BLOCKED, BLOCKED])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=("Place order",))

    assert result == LoopResult(
        state="blocked", steps=1, reason=BLOCKED_REASON
    )
    assert len(observe.pages) == 1
    assert source.calls == 1
    assert len(act.calls) == 1


@pytest.mark.parametrize(
    ("scenario", "expected_reason"),
    [
        ("bound", STEP_LIMIT_REASON),
        ("refusal", BLOCKED_REASON),
    ],
)
def test_two_blocked_causes_differ_by_reason(
    monkeypatch, scenario, expected_reason
):
    page = object()
    observe = FakeObserve([_snapshot("0")])
    source = FakeDecisionSource([Decision(kind="click", index=0)])
    if scenario == "bound":
        act = FakeGuardedAct([STALE])
    else:
        act = FakeGuardedAct([BLOCKED])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=1, blocklist=("Place order",))

    assert result.state == "blocked"
    assert result.steps == 1
    assert result.reason == expected_reason
    assert STEP_LIMIT_REASON != BLOCKED_REASON


def test_blocklist_is_required(monkeypatch):
    page = object()
    observe = FakeObserve([])
    source = FakeDecisionSource([])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    with pytest.raises(TypeError):
        run(page, source, max_steps=1)
    with pytest.raises(TypeError):
        run(page, source, 1, ())
    assert observe.pages == []
    assert source.calls == 0
    assert act.calls == []


def test_blocked_result_after_stale_counts_steps(monkeypatch):
    page = object()
    first = _snapshot("1")
    second = _snapshot("2")
    observe = FakeObserve([first, second])
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="click", index=1)]
    )
    act = FakeGuardedAct([STALE, BLOCKED])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=("Place order",))

    assert result == LoopResult(
        state="blocked", steps=2, reason=BLOCKED_REASON
    )
    assert len(observe.pages) == 2
    assert act.calls[1][1] == second


def test_real_guard_blocks_listed_label_without_calling_act(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_control(index=0, label="Place order")])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([Decision(kind="click", index=0)])
    real_act = FakeGuardAct()
    monkeypatch.setattr(loop, "observe", observe)
    monkeypatch.setattr(guard, "act", real_act)

    result = run(page, source, max_steps=5, blocklist=["Place order"])

    assert result == LoopResult(
        state="blocked", steps=1, reason=guard.BLOCKED_REASON
    )
    assert real_act.calls == []


def test_real_guard_delegates_allowed_label_to_act(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_control(index=0, label="Search")])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="done", index=0)]
    )
    real_act = FakeGuardAct(
        ActionResult(status="done", reason="the click was dispatched")
    )
    monkeypatch.setattr(loop, "observe", observe)
    monkeypatch.setattr(guard, "act", real_act)

    result = run(page, source, max_steps=5, blocklist=("Place order",))

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)
    assert len(real_act.calls) == 1


def test_done_act_continues_to_next_step(monkeypatch):
    page = object()
    first = _snapshot("1")
    second = _snapshot("2")
    observe = FakeObserve([first, second, _snapshot("3")])
    source = FakeDecisionSource(
        [
            Decision(kind="click", index=0),
            Decision(kind="click", index=1),
            Decision(kind="done", index=0),
        ]
    )
    done = ActionResult(status="done", reason="the click was dispatched")
    act = FakeGuardedAct([done, done])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert len(observe.pages) == 3
    assert len(act.calls) == 2
    assert act.calls[1][1] == second
    assert result == LoopResult(state="done", steps=3, reason=SOURCE_DONE)


def test_source_done_ends_run_without_act(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("0")])
    source = FakeDecisionSource([Decision(kind="done", index=0)])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert result == LoopResult(state="done", steps=1, reason=SOURCE_DONE)
    assert act.calls == []


def test_done_acts_until_step_bound_return_blocked(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("1"), _snapshot("2")])
    source = FakeDecisionSource(
        [Decision(kind="click", index=0), Decision(kind="click", index=0)]
    )
    done = ActionResult(status="done", reason="the click was dispatched")
    act = FakeGuardedAct([done, done])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=2, blocklist=())

    assert result == LoopResult(
        state="blocked", steps=2, reason=STEP_LIMIT_REASON
    )
    assert len(act.calls) == 2


def test_max_inert_steps_is_required(monkeypatch):
    _patch(monkeypatch, FakeObserve([]), FakeGuardedAct([]))

    with pytest.raises(TypeError):
        loop.run(
            object(),
            FakeDecisionSource([]),
            max_steps=0,
            blocklist=(),
            allowlist=ALLOWLIST,
        )


def test_unchanged_page_ends_blocked_at_the_limit(monkeypatch):
    observe = FakeObserve([_snapshot("0")] * 3)
    source = FakeDecisionSource([CLICK] * 2)
    act = FakeGuardedAct([ACTED] * 2)
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=2
    )

    assert result == LoopResult(state="blocked", steps=3, reason=INERT)
    assert len(act.calls) == 2


def test_inert_limit_is_checked_before_choose(monkeypatch):
    events = []
    observe = FakeObserve([_snapshot("0")] * 2, events)
    source = FakeDecisionSource([CLICK], events)
    act = FakeGuardedAct([ACTED], events)
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=1
    )

    assert result == LoopResult(state="blocked", steps=2, reason=INERT)
    assert events == ["observe", "choose", "act", "observe"]


def test_changed_page_resets_the_inert_count(monkeypatch):
    first = _snapshot("1")
    second = _snapshot("2")
    observe = FakeObserve([first, first, second, second, _snapshot("3")])
    source = FakeDecisionSource([CLICK] * 4 + [FINISH])
    act = FakeGuardedAct([ACTED] * 4)
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=8, blocklist=(), max_inert_steps=2
    )

    assert result == LoopResult(state="done", steps=5, reason=SOURCE_DONE)


def test_observation_id_is_ignored_when_comparing(monkeypatch):
    first = _snapshot("0").model_copy(update={"observation_id": "a"})
    second = _snapshot("0").model_copy(update={"observation_id": "b"})
    observe = FakeObserve([first, second])
    source = FakeDecisionSource([CLICK])
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=1
    )

    assert result == LoopResult(state="blocked", steps=2, reason=INERT)


def test_change_outside_fingerprint_is_not_inert(monkeypatch):
    first = _snapshot("0")
    changed = Page(
        url="https://example.test/", title="Example", text_summary="new"
    )
    second = first.model_copy(update={"page": changed})
    observe = FakeObserve([first, second])
    source = FakeDecisionSource([CLICK, FINISH])
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=1
    )

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)


def test_stale_resets_the_inert_count(monkeypatch):
    observe = FakeObserve([_snapshot("0")] * 4)
    source = FakeDecisionSource([CLICK] * 3 + [FINISH])
    act = FakeGuardedAct([ACTED, STALE, ACTED])
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=8, blocklist=(), max_inert_steps=2
    )

    assert result == LoopResult(state="done", steps=4, reason=SOURCE_DONE)


def test_step_limit_wins_before_inert_limit(monkeypatch):
    observe = FakeObserve([_snapshot("0")] * 2)
    source = FakeDecisionSource([CLICK] * 2)
    act = FakeGuardedAct([ACTED] * 2)
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=2, blocklist=(), max_inert_steps=5
    )

    assert result == LoopResult(
        state="blocked", steps=2, reason=STEP_LIMIT_REASON
    )


def test_source_done_below_inert_limit_is_done(monkeypatch):
    observe = FakeObserve([_snapshot("0")] * 2)
    source = FakeDecisionSource([CLICK, FINISH])
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=2
    )

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)


def test_decision_error_ends_run_as_error_without_act(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("0")])
    source = RaisingDecisionSource(DecisionError("the response was rejected"))
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert result == LoopResult(
        state="error", steps=1, reason="the response was rejected"
    )
    assert act.calls == []
    assert observe.pages == [page]
    assert source.calls == 1


def test_decision_error_after_done_act_counts_steps(monkeypatch):
    class ClickThenRaise:
        def __init__(self, error):
            self._error = error
            self.calls = 0

        def choose(self, snapshot, history=()):
            self.calls += 1
            if self.calls == 1:
                return CLICK
            raise self._error

    page = object()
    observe = FakeObserve([_snapshot("1"), _snapshot("2")])
    source = ClickThenRaise(DecisionError("the response was rejected"))
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert result == LoopResult(
        state="error", steps=2, reason="the response was rejected"
    )
    assert len(act.calls) == 1
    assert source.calls == 2


def test_source_blocked_ends_run_as_blocked_without_act(monkeypatch):
    page = object()
    observe = FakeObserve([_snapshot("0")])
    source = FakeDecisionSource([Decision(kind="blocked", index=0)])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    result = run(page, source, max_steps=5, blocklist=())

    assert result == LoopResult(
        state="blocked", steps=1, reason=SOURCE_BLOCKED_REASON
    )
    assert act.calls == []
    assert SOURCE_BLOCKED_REASON != BLOCKED_REASON
    assert SOURCE_BLOCKED_REASON != STEP_LIMIT_REASON


def _text_input(index: int = 0, label: str | None = "City") -> Control:
    return _control(
        index=index,
        label=label,
        control_type="text_input",
        text_input_allowed=True,
    )


def _fill(index: int = 0) -> Decision:
    return Decision(kind="fill", index=index)


def test_fill_without_text_asks_helper_and_acts_with_reply(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText(["Lisbon"])

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=helper,
    )

    assert act.calls == [
        (page, snapshot, 0, "fill", (), "Lisbon", None)
    ]
    assert helper.calls == [("book a hotel", "City")]
    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)


def test_helper_is_called_after_choose_and_before_act(monkeypatch):
    events = []
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot], events=events)
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)], events=events
    )
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")],
        events=events,
    )
    _patch(monkeypatch, observe, act)

    class EventFieldText:
        def write(self, goal, label):
            events.append("helper")
            return "Lisbon"

    run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=EventFieldText(),
    )

    assert events == ["observe", "choose", "helper", "act", "observe", "choose"]


def test_fill_without_text_on_blocklisted_label_blocks_without_helper(
    monkeypatch,
):
    page = object()
    snapshot = _snapshot_with(
        [_text_input(label="Place order")]
    )
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    real_act = FakeGuardAct()
    monkeypatch.setattr(loop, "observe", observe)
    monkeypatch.setattr(guard, "act", real_act)
    helper = FakeFieldText(["Lisbon"])

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=["Place order"],
        field_text=helper,
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=BLOCKED_REASON
    )
    assert helper.calls == []
    assert real_act.calls == []


def test_helper_none_ends_blocked(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([None])

    result = run(
        page, source, max_steps=5, blocklist=(), field_text=helper
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=EMPTY_TEXT_REASON
    )
    assert act.calls == []


def test_helper_empty_string_ends_blocked(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([""])

    result = run(
        page, source, max_steps=5, blocklist=(), field_text=helper
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=EMPTY_TEXT_REASON
    )
    assert act.calls == []


@pytest.mark.parametrize("reply", [42, True, b"Lisbon"])
def test_helper_invalid_type_ends_error(monkeypatch, reply):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([reply])

    result = run(
        page, source, max_steps=5, blocklist=(), field_text=helper
    )

    assert result == LoopResult(
        state="error", steps=1, reason=INVALID_REPLY_REASON
    )
    assert act.calls == []


def test_helper_too_long_ends_error(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    reply = "Lisbon " * 400
    helper = FakeFieldText([reply])

    result = run(
        page, source, max_steps=5, blocklist=(), field_text=helper
    )

    assert result == LoopResult(
        state="error", steps=1, reason=INVALID_REPLY_REASON
    )
    assert reply not in result.reason
    assert act.calls == []


def test_helper_accepts_2000_characters(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)
    reply = "a" * 2000
    helper = FakeFieldText([reply])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert act.calls[0][5] == reply


def test_helper_error_ends_error(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([FieldTextError("boom")])

    result = run(
        page, source, max_steps=5, blocklist=(), field_text=helper
    )

    assert result == LoopResult(
        state="error", steps=1, reason=HELPER_ERROR_REASON
    )
    assert "boom" not in result.reason
    assert act.calls == []


def test_fill_with_text_skips_helper(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [Decision(kind="fill", index=0, text="Lisbon"), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert helper.calls == []
    assert act.calls[0][5] == "Lisbon"


def test_fill_without_text_and_no_helper_keeps_current_behaviour(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)

    run(page, source, max_steps=5, blocklist=())

    assert act.calls == [
        (page, snapshot, 0, "fill", (), None, None)
    ]


def test_fill_without_text_on_non_text_control_skips_helper(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_control(label="City")])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="error", reason="the control cannot be filled")]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert helper.calls == []


def test_fill_without_text_on_read_only_text_input_skips_helper(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_control(label="City", control_type="text_input")])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="error", reason="the control cannot be filled")]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert helper.calls == []


def test_fill_without_text_on_disabled_text_input_skips_helper(monkeypatch):
    page = object()
    control = _control(
        label="City", control_type="text_input", text_input_allowed=False
    ).model_copy(update={"actionable": False, "disabled": True})
    snapshot = _snapshot_with([control])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="error", reason="the control cannot be filled")]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert helper.calls == []


def test_fill_without_text_on_missing_index_skips_helper(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input(index=1)])
    observe = FakeObserve([snapshot, snapshot])
    source = FakeDecisionSource(
        [_fill(index=0), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [ActionResult(status="error", reason="the index is not in the snapshot")]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert helper.calls == []


def test_helper_not_called_for_click_or_set_checked(monkeypatch):
    page = object()
    snapshot = _snapshot_with(
        [
            _control(index=0, label="Search"),
            _control(index=1, label="Breakfast", control_type="checkbox"),
        ]
    )
    observe = FakeObserve([snapshot, snapshot, snapshot])
    source = FakeDecisionSource(
        [
            Decision(kind="click", index=0),
            Decision(kind="set_checked", index=1, wanted=True),
            Decision(kind="done", index=0),
        ]
    )
    act = FakeGuardedAct(
        [
            ActionResult(status="done", reason="the click was dispatched"),
            ActionResult(status="done", reason="the box was set"),
        ]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText([])

    run(page, source, max_steps=5, blocklist=(), field_text=helper)

    assert helper.calls == []


def test_first_choose_gets_empty_history(monkeypatch):
    observe = FakeObserve([_snapshot("1")])
    source = FakeDecisionSource([FINISH])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)

    run(object(), source, max_steps=5, blocklist=())

    assert source.histories == [[]]


def test_done_click_adds_history_entry_before_next_choose(monkeypatch):
    first = _snapshot_with([_control(index=0, label="Search")])
    second = _snapshot("1")
    observe = FakeObserve([first, second])
    source = FakeDecisionSource([CLICK, FINISH])
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    run(object(), source, max_steps=5, blocklist=())

    assert source.histories == [
        [],
        [
            {
                "operation": "click",
                "control_type": "button",
                "accessible_label": "Search",
                "page_changed": True,
            }
        ],
    ]


def test_check_and_uncheck_map_to_operations(monkeypatch):
    snapshot = _snapshot_with(
        [_control(index=0, label="News", control_type="checkbox")]
    )
    observe = FakeObserve([snapshot, snapshot, snapshot])
    source = FakeDecisionSource(
        [
            Decision(kind="set_checked", index=0, wanted=True),
            Decision(kind="set_checked", index=0, wanted=False),
            FINISH,
        ]
    )
    act = FakeGuardedAct(
        [
            ActionResult(status="done", reason="the box was set"),
            ActionResult(status="done", reason="the box was set"),
        ]
    )
    _patch(monkeypatch, observe, act)

    run(object(), source, max_steps=5, blocklist=())

    assert [entry["operation"] for entry in source.histories[2]] == [
        "check",
        "uncheck",
    ]
    assert [entry["control_type"] for entry in source.histories[2]] == [
        "checkbox",
        "checkbox",
    ]


def test_type_text_entry_never_holds_typed_text(monkeypatch):
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot, snapshot])
    source = FakeDecisionSource(
        [
            Decision(kind="fill", index=0, text="Lisbon"),
            _fill(),
            FINISH,
        ]
    )
    done = ActionResult(status="done", reason="the text was filled")
    act = FakeGuardedAct([done, done])
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText(["Porto"])

    run(object(), source, max_steps=5, blocklist=(), field_text=helper)

    entries = source.histories[2]
    assert [entry["operation"] for entry in entries] == ["type_text", "type_text"]
    for entry in entries:
        assert set(entry) == {
            "operation",
            "control_type",
            "accessible_label",
            "page_changed",
        }
        assert "Lisbon" not in str(entry)
        assert "Porto" not in str(entry)


def test_unchanged_page_marks_entry_page_changed_false(monkeypatch):
    snapshot = _snapshot_with([_control(0, "Search", "button")])
    observe = FakeObserve([snapshot, snapshot, snapshot])
    source = FakeDecisionSource([CLICK, CLICK, FINISH])
    act = FakeGuardedAct([ACTED, ACTED])
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=2
    )

    assert result == LoopResult(state="blocked", steps=3, reason=INERT)
    assert source.histories == [
        [],
        [
            {
                "operation": "click",
                "control_type": "button",
                "accessible_label": "Search",
                "page_changed": False,
            }
        ],
    ]


def test_stale_blocked_and_error_add_no_entry(monkeypatch):
    first = _snapshot("1")
    second = _snapshot("2")
    observe = FakeObserve([first, second, _snapshot("3")])
    source = FakeDecisionSource([CLICK, CLICK, FINISH])
    act = FakeGuardedAct([STALE, ACTED])
    _patch(monkeypatch, observe, act)

    run(object(), source, max_steps=5, blocklist=())

    assert source.histories[1] == []
    assert len(source.histories[2]) == 1

    blocked_observe = FakeObserve([first])
    blocked_source = FakeDecisionSource([CLICK])
    blocked_act = FakeGuardedAct([BLOCKED])
    _patch(monkeypatch, blocked_observe, blocked_act)
    run(object(), blocked_source, max_steps=5, blocklist=())
    assert blocked_source.histories == [[]]

    error_observe = FakeObserve([first])
    error_source = FakeDecisionSource([CLICK])
    error_act = FakeGuardedAct(
        [ActionResult(status="error", reason="the click failed")]
    )
    _patch(monkeypatch, error_observe, error_act)
    run(object(), error_source, max_steps=5, blocklist=())
    assert error_source.histories == [[]]


def test_history_accumulates_oldest_first(monkeypatch):
    controls = [
        _control(index=0, label="First"),
        _control(index=1, label="Second"),
    ]
    first = _snapshot_with(controls)
    second = first.model_copy(update={"fingerprint": "sha256:" + "1" * 64})
    third = first.model_copy(update={"fingerprint": "sha256:" + "2" * 64})
    observe = FakeObserve([first, second, third])
    source = FakeDecisionSource(
        [
            Decision(kind="click", index=0),
            Decision(kind="click", index=1),
            FINISH,
        ]
    )
    act = FakeGuardedAct([ACTED, ACTED])
    _patch(monkeypatch, observe, act)

    run(object(), source, max_steps=5, blocklist=())

    assert [entry["accessible_label"] for entry in source.histories[1]] == [
        "First"
    ]
    assert [entry["accessible_label"] for entry in source.histories[2]] == [
        "First",
        "Second",
    ]


def test_missing_control_index_gives_none_type_and_label(monkeypatch):
    observe = FakeObserve([_snapshot("1"), _snapshot("2")])
    source = FakeDecisionSource([CLICK, FINISH])
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    run(object(), source, max_steps=5, blocklist=())

    assert source.histories[1] == [
        {
            "operation": "click",
            "control_type": None,
            "accessible_label": None,
            "page_changed": True,
        }
    ]


def test_inert_limit_still_returns_blocked_before_choose(monkeypatch):
    events = []
    observe = FakeObserve([_snapshot("0")] * 3, events)
    source = FakeDecisionSource([CLICK], events)
    act = FakeGuardedAct([ACTED], events)
    _patch(monkeypatch, observe, act)

    result = run(
        object(), source, max_steps=5, blocklist=(), max_inert_steps=1
    )

    assert result == LoopResult(state="blocked", steps=2, reason=INERT)
    assert source.calls == 1
    assert events == ["observe", "choose", "act", "observe"]


def test_helper_cap_blocks_before_extra_call(monkeypatch):
    page = object()
    first = _snapshot_with([_text_input()])
    second = _snapshot_with([_text_input(), _text_input(index=1, label="Town")])
    observe = FakeObserve([first, second, second])
    source = FakeDecisionSource(
        [_fill(), _fill(index=1), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [
            ActionResult(status="done", reason="the text was filled"),
            ActionResult(status="done", reason="the text was filled"),
        ]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText(["Lisbon", "Sintra"])

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=helper,
        max_field_text_calls=1,
    )

    assert result == LoopResult(
        state="blocked", steps=2, reason=loop.FIELD_TEXT_CAP_REASON
    )
    assert helper.calls == [("book a hotel", "City")]
    assert len(act.calls) == 1


def test_helper_cap_none_allows_every_call(monkeypatch):
    page = object()
    first = _snapshot_with([_text_input()])
    second = _snapshot_with([_text_input(), _text_input(index=1, label="Town")])
    observe = FakeObserve([first, second, second])
    source = FakeDecisionSource(
        [_fill(), _fill(index=1), Decision(kind="done", index=0)]
    )
    act = FakeGuardedAct(
        [
            ActionResult(status="done", reason="the text was filled"),
            ActionResult(status="done", reason="the text was filled"),
        ]
    )
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText(["Lisbon", "Sintra"])

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=helper,
        max_field_text_calls=None,
    )

    assert result == LoopResult(state="done", steps=3, reason=SOURCE_DONE)
    assert len(helper.calls) == 2


def test_helper_cap_zero_blocks_first_call(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    helper = FakeFieldText(["Lisbon"])

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=helper,
        max_field_text_calls=0,
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=loop.FIELD_TEXT_CAP_REASON
    )
    assert helper.calls == []
    assert act.calls == []


def test_helper_error_outcome_emits_field_text_event(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot])
    source = FakeDecisionSource([_fill()])
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    records, sink = _event_records()

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=FakeFieldText([FieldTextError("boom")]),
        event_sink=sink,
    )

    assert result == LoopResult(
        state="error", steps=1, reason=HELPER_ERROR_REASON
    )
    field_event = next(e for e in records if e.kind == "field_text")
    assert field_event.data == {
        "index": 0,
        "outcome": "error",
        "reason": HELPER_ERROR_REASON,
    }


def test_helper_cap_not_touched_by_click(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot, _snapshot("1")])
    source = FakeDecisionSource([CLICK, FINISH])
    act = FakeGuardedAct([ACTED])
    _patch(monkeypatch, observe, act)

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        max_field_text_calls=0,
    )

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)


def _event_records():
    records = []

    class Sink:
        def __call__(self, event):
            records.append(event)

    return records, Sink()


def test_events_follow_step_phases_in_order(monkeypatch):
    page = object()
    tracker = []
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, snapshot], tracker)
    source = FakeDecisionSource([_fill(), FINISH], tracker)
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")], tracker
    )
    _patch(monkeypatch, observe, act)
    records, sink = _event_records()

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        field_text=FakeFieldText(["Lisbon"]),
        event_sink=sink,
    )

    assert result == LoopResult(state="done", steps=2, reason=SOURCE_DONE)
    assert [(e.step, e.kind) for e in records] == [
        (1, "observe"),
        (1, "choose"),
        (1, "field_text"),
        (1, "act"),
        (2, "observe"),
        (2, "choose"),
    ]
    assert records[0].data == {
        "fingerprint": snapshot.fingerprint,
        "control_count": 1,
        "page_changed": None,
    }
    assert records[1].data == {
        "outcome": "chosen",
        "kind": "fill",
        "index": 0,
        "reason": None,
    }
    assert records[2].data == {
        "index": 0,
        "outcome": "text",
        "reason": None,
    }
    assert "Lisbon" not in repr(records[2].data)
    assert records[3].data == {
        "kind": "fill",
        "index": 0,
        "status": "done",
        "reason": None,
        "inert_count": 0,
    }
    assert records[4].data["page_changed"] is False
    assert records[5].data == {
        "outcome": "chosen",
        "kind": "done",
        "index": 0,
        "reason": None,
    }


def test_event_sink_does_not_change_loop_result(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    script = [_fill(), FINISH]

    def execute(sink):
        observe = FakeObserve([snapshot, _snapshot("1")])
        source = FakeDecisionSource(script)
        act = FakeGuardedAct(
            [ActionResult(status="done", reason="the text was filled")]
        )
        _patch(monkeypatch, observe, act)
        return run(
            page,
            source,
            max_steps=5,
            blocklist=(),
            field_text=FakeFieldText(["Lisbon"]),
            event_sink=sink,
        )

    records, sink = _event_records()
    with_sink = execute(sink)
    without_sink = execute(None)

    assert with_sink == without_sink
    assert records


def test_event_sink_exception_propagates(monkeypatch):
    page = object()
    snapshot = _snapshot_with([_text_input()])
    observe = FakeObserve([snapshot, _snapshot("1")])
    source = FakeDecisionSource([_fill(), FINISH])
    act = FakeGuardedAct(
        [ActionResult(status="done", reason="the text was filled")]
    )
    _patch(monkeypatch, observe, act)

    def sink(event):
        raise RuntimeError("sink failed")

    with pytest.raises(RuntimeError, match="sink failed"):
        run(
            page,
            source,
            max_steps=5,
            blocklist=(),
            field_text=FakeFieldText(["Lisbon"]),
            event_sink=sink,
        )


def test_events_record_error_outcomes(monkeypatch):
    observe = RaisingObserve()
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    records, sink = _event_records()

    result = run(
        object(),
        FakeDecisionSource([]),
        max_steps=5,
        blocklist=(),
        event_sink=sink,
    )

    assert result == LoopResult(
        state="error", steps=1, reason=OBSERVE_FAILED_REASON
    )
    assert [(e.step, e.kind) for e in records] == [(1, "observe")]
    assert records[0].data["error"] == OBSERVE_FAILED_REASON


def test_choose_event_records_decision_error(monkeypatch):
    page = object()
    snapshot = _snapshot("0")
    observe = FakeObserve([snapshot])
    source = RaisingDecisionSource(DecisionError("no decision"))
    act = FakeGuardedAct([])
    _patch(monkeypatch, observe, act)
    records, sink = _event_records()

    result = run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        event_sink=sink,
    )

    assert result.state == "error"
    assert [e.kind for e in records] == ["observe", "choose"]
    assert records[1].data["outcome"] == "error"
    assert records[1].data["reason"] == result.reason


def _serve_html(page, url: str, html: str) -> None:
    page.route(
        url,
        lambda route: route.fulfill(
            status=200,
            content_type="text/html; charset=utf-8",
            body=html,
        ),
    )


class NavigatingAct:
    def __init__(self, page, url: str):
        self._page = page
        self._url = url
        self.calls = 0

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
        self.calls += 1
        self._page.goto(self._url)
        return ActionResult(status="done", reason="the click was dispatched")


class NavigatingDoneSource:
    goal = "book a hotel"

    def __init__(self, page, url: str):
        self._page = page
        self._url = url
        self.calls = 0

    def choose(self, snapshot, history=()):
        self.calls += 1
        self._page.goto(self._url)
        return Decision(kind="done", index=0)


def test_off_list_landing_is_blocked_before_source_is_asked(
    page, fixture_url, monkeypatch
):
    page.goto(fixture_url("basic_page.html"))
    source = FakeDecisionSource([CLICK])
    real_act = FakeGuardAct()
    monkeypatch.setattr(guard, "act", real_act)

    result = loop.run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        allowlist=ALLOWLIST,
        max_inert_steps=1,
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=URL_BLOCKED_REASON
    )
    assert source.calls == 0
    assert real_act.calls == []


def test_landing_off_list_after_action_ends_blocked_before_choose(
    page, fixture_url, monkeypatch
):
    _serve_html(page, "https://off-list.test/**", "<p>off list</p>")
    page.goto(fixture_url("basic_page.html"))
    source = FakeDecisionSource([CLICK, CLICK])
    navigating = NavigatingAct(page, OFF_LIST_URL)
    monkeypatch.setattr(guard, "act", navigating)
    records, sink = _event_records()

    result = loop.run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        allowlist=HOTEL_ALLOWLIST,
        max_inert_steps=1,
        event_sink=sink,
    )

    assert result == LoopResult(
        state="blocked", steps=2, reason=URL_BLOCKED_REASON
    )
    assert source.calls == 1
    assert navigating.calls == 1
    assert [(e.step, e.kind) for e in records] == [
        (1, "observe"),
        (1, "choose"),
        (1, "act"),
        (2, "observe"),
    ]


def test_landing_off_list_on_last_step_ends_blocked(page, fixture_url, monkeypatch):
    _serve_html(page, "https://off-list.test/**", "<p>off list</p>")
    page.goto(fixture_url("basic_page.html"))
    source = FakeDecisionSource([CLICK])
    navigating = NavigatingAct(page, OFF_LIST_URL)
    monkeypatch.setattr(guard, "act", navigating)

    result = loop.run(
        page,
        source,
        max_steps=1,
        blocklist=(),
        allowlist=HOTEL_ALLOWLIST,
        max_inert_steps=1,
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=URL_BLOCKED_REASON
    )
    assert source.calls == 1
    assert navigating.calls == 1


def test_source_done_after_landing_off_list_ends_blocked(page, fixture_url):
    _serve_html(page, "https://off-list.test/**", "<p>off list</p>")
    page.goto(fixture_url("basic_page.html"))
    source = NavigatingDoneSource(page, OFF_LIST_URL)

    result = loop.run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        allowlist=HOTEL_ALLOWLIST,
        max_inert_steps=1,
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=URL_BLOCKED_REASON
    )
    assert source.calls == 1


def test_new_tab_is_closed_and_ends_blocked(page, monkeypatch):
    _serve_html(
        page,
        "https://hotel.test/tab_page.html",
        '<a href="https://hotel.test/basic_page.html" target="_blank">Open</a>',
    )
    page.goto("https://hotel.test/tab_page.html")
    source = FakeDecisionSource([Decision(kind="click", index=0)])

    result = loop.run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        allowlist=HOTEL_ALLOWLIST,
        max_inert_steps=1,
    )

    assert result == LoopResult(
        state="blocked", steps=1, reason=URL_BLOCKED_REASON
    )
    assert len(page.context.pages) == 1
    assert page.url == "https://hotel.test/tab_page.html"


def test_tab_opened_before_run_stays_open(page):
    page.goto("https://hotel.test/basic_page.html")
    other = page.context.new_page()
    other.goto("https://hotel.test/basic_page.html")
    source = FakeDecisionSource([FINISH])

    result = loop.run(
        page,
        source,
        max_steps=5,
        blocklist=(),
        allowlist=HOTEL_ALLOWLIST,
        max_inert_steps=1,
    )

    assert result == LoopResult(
        state="done", steps=1, reason="the source suggested done"
    )
    assert len(page.context.pages) == 2
    assert not other.is_closed()
