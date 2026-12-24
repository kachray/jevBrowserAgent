"""Bounded agent loop with stale handling and a fake decision source."""

from __future__ import annotations

from collections.abc import Collection
from typing import Literal, Protocol

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page
from pydantic import BaseModel, ConfigDict

from typed_browse.browser.observe import observe
from typed_browse.policy.guard import guarded_act
from typed_browse.snapshot import Snapshot

TerminalState = Literal["done", "blocked", "error"]
STEP_LIMIT_REASON = "the step limit was reached"
OBSERVE_FAILED_REASON = "the page could not be read"
SOURCE_DONE_REASON = "the source suggested done"
SOURCE_BLOCKED_REASON = "the source suggested blocked"
INERT_REASON = "the page did not change after repeated actions"


class DecisionError(Exception):
    """A source could not produce a decision. The reason is a fixed string."""


class Decision(BaseModel):
    """One fake decision. Not a Jev shape."""

    model_config = ConfigDict(extra="forbid", strict=True)

    kind: str
    index: int
    text: str | None = None
    wanted: bool | None = None


class DecisionSource(Protocol):
    """Interface for the code that picks one decision per step."""

    def choose(self, snapshot: Snapshot) -> Decision: ...


class LoopResult(BaseModel):
    """Terminal state, step count and short reason for a run."""

    model_config = ConfigDict(extra="forbid", strict=True)

    state: TerminalState
    steps: int
    reason: str


def run(
    page: Page,
    source: DecisionSource,
    *,
    max_steps: int,
    blocklist: Collection[str],
    max_inert_steps: int,
) -> LoopResult:
    """Run at most max_steps steps of observe, choose and guarded_act.

    Each step starts from a fresh observation, and one decision is used for at
    most one guarded_act call. A stale result drops the decision and the next
    step re-observes. A done result from the action also moves on to the next
    step. Every step counts toward max_steps. No retry, no backoff, no trace
    and no verifier run here.

    An action is inert when it is done and the next snapshot equals the one
    it was chosen from, ignoring observation_id. After max_inert_steps inert
    actions in a row the run ends as blocked, before the source is asked
    again. A changed page or a stale result resets the count.

    A decision of kind "done" ends the run as done without calling
    guarded_act. It is a suggestion from the source, not a verified pass.

    A decision of kind "blocked" ends the run as blocked without calling
    guarded_act. A DecisionError from the source ends the run as error with
    its message as the reason, and the source is not asked again.

    The policy wrapper guarded_act runs before act and a blocked result ends
    the run with the wrapper's reason.
    """
    steps = 0
    inert_steps = 0
    acted_on = None
    for _ in range(max_steps):
        steps += 1
        try:
            snapshot = observe(page)
        except PlaywrightError:
            return LoopResult(
                state="error", steps=steps, reason=OBSERVE_FAILED_REASON
            )
        observed = snapshot.model_dump(exclude={"observation_id"})
        if acted_on is not None:
            if observed == acted_on:
                inert_steps += 1
                if inert_steps >= max_inert_steps:
                    return LoopResult(
                        state="blocked", steps=steps, reason=INERT_REASON
                    )
            else:
                inert_steps = 0
            acted_on = None
        try:
            decision = source.choose(snapshot)
        except DecisionError as error:
            return LoopResult(state="error", steps=steps, reason=str(error))
        if decision.kind == "done":
            return LoopResult(
                state="done", steps=steps, reason=SOURCE_DONE_REASON
            )
        if decision.kind == "blocked":
            return LoopResult(
                state="blocked", steps=steps, reason=SOURCE_BLOCKED_REASON
            )
        result = guarded_act(
            page,
            snapshot,
            decision.index,
            decision.kind,
            blocklist=blocklist,
            text=decision.text,
            wanted=decision.wanted,
        )
        if result.status == "stale":
            inert_steps = 0
            continue
        if result.status == "done":
            acted_on = observed
            continue
        if result.status == "blocked":
            return LoopResult(
                state="blocked", steps=steps, reason=result.reason
            )
        return LoopResult(state="error", steps=steps, reason=result.reason)
    return LoopResult(state="blocked", steps=steps, reason=STEP_LIMIT_REASON)
