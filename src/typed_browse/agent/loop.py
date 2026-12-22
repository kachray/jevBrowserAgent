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
) -> LoopResult:
    """Run at most max_steps steps of observe, choose and guarded_act.

    Each step starts from a fresh observation, and one decision is used for at
    most one guarded_act call. A stale result drops the decision and the next
    step re-observes. A done result from the action also moves on to the next
    step. Every step counts toward max_steps. No retry, no backoff, no trace
    and no verifier run here.

    A decision of kind "done" ends the run as done without calling
    guarded_act. It is a suggestion from the source, not a verified pass.

    The policy wrapper guarded_act runs before act and a blocked result ends
    the run with the wrapper's reason.
    """
    steps = 0
    for _ in range(max_steps):
        steps += 1
        try:
            snapshot = observe(page)
        except PlaywrightError:
            return LoopResult(
                state="error", steps=steps, reason=OBSERVE_FAILED_REASON
            )
        decision = source.choose(snapshot)
        if decision.kind == "done":
            return LoopResult(
                state="done", steps=steps, reason=SOURCE_DONE_REASON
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
        if result.status in ("stale", "done"):
            continue
        if result.status == "blocked":
            return LoopResult(
                state="blocked", steps=steps, reason=result.reason
            )
        return LoopResult(state="error", steps=steps, reason=result.reason)
    return LoopResult(state="blocked", steps=steps, reason=STEP_LIMIT_REASON)
