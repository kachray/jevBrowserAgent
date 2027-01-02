"""Bounded agent loop with stale handling and a fake decision source."""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page
from pydantic import BaseModel, ConfigDict

from menu_browse.browser.observe import observe
from menu_browse.llm.field_text import FieldText, FieldTextError, validate_reply
from menu_browse.policy.guard import guarded_act, label_blocked
from menu_browse.policy.urls import URL_BLOCKED_REASON, Allowlist, is_allowed
from menu_browse.snapshot import Snapshot

TerminalState = Literal["done", "blocked", "error"]
Operation = Literal["click", "check", "uncheck", "type_text"]
STEP_LIMIT_REASON = "the step limit was reached"
OBSERVE_FAILED_REASON = "the page could not be read"
SOURCE_DONE_REASON = "the source suggested done"
SOURCE_BLOCKED_REASON = "the source suggested blocked"
INERT_REASON = "the page did not change after repeated actions"
EMPTY_TEXT_REASON = "the text helper returned no text"
HELPER_ERROR_REASON = "the text helper failed"
FIELD_TEXT_CAP_REASON = "the text helper call cap was reached"
NEW_TAB_GRACE_MS = 300


@dataclass(frozen=True)
class LoopEvent:
    """One step-phase trace event. Data holds no typed text."""

    step: int
    kind: Literal["observe", "choose", "field_text", "act"]
    data: dict[str, Any]


class DecisionError(Exception):
    """A source could not produce a decision. The reason is a fixed string."""


class Decision(BaseModel):
    """One fake decision. Not a decider shape."""

    model_config = ConfigDict(extra="forbid", strict=True)

    kind: str
    index: int
    text: str | None = None
    wanted: bool | None = None


class ActionEntry(BaseModel):
    """One completed action for the source. Never holds typed text."""

    model_config = ConfigDict(extra="forbid", strict=True)

    operation: Operation
    control_type: str | None
    accessible_label: str | None
    page_changed: bool


class DecisionSource(Protocol):
    """Interface for the code that picks one decision per step."""

    goal: str

    def choose(
        self, snapshot: Snapshot, history: Sequence[ActionEntry] = ()
    ) -> Decision: ...


def _operation(decision: Decision) -> Operation:
    if decision.kind == "click":
        return "click"
    if decision.kind == "set_checked":
        return "check" if decision.wanted else "uncheck"
    return "type_text"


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
    allowlist: Allowlist,
    max_inert_steps: int,
    field_text: FieldText | None = None,
    max_field_text_calls: int | None = None,
    event_sink: Callable[[LoopEvent], Any] | None = None,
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

    A done action becomes an ActionEntry once the next snapshot is read. The
    entry holds the operation, the control type, the accessible label and
    page_changed, which is true when that snapshot differs from the one the
    action was chosen from, ignoring observation_id. It never holds typed
    text, and a stale result adds no entry. The loop keeps every entry from
    the run in order and passes a tuple copy to source.choose with each
    snapshot.

    A decision of kind "done" ends the run as done without calling
    guarded_act. It is a suggestion from the source, not a verified pass.

    A decision of kind "blocked" ends the run as blocked without calling
    guarded_act. A DecisionError from the source ends the run as error with
    its message as the reason, and the source is not asked again.

    A decision of kind "fill" with no text, aimed at an actionable text input
    that allows input, takes its text from field_text when one is given. The
    label blocklist is checked first, so a listed field never reaches the
    helper. No text ends the run as blocked; a helper failure or invalid text
    ends it as error. None of these act.

    The policy wrapper guarded_act runs before act and a blocked result ends
    the run with the wrapper's reason. The live page URL is checked against
    the allowlist after every observation and once more when the run ends; an
    off-list URL or a new tab in the context closes the tab and ends the run
    as blocked.

    When max_field_text_calls is set, a helper call is counted just before it
    is sent. A call that would exceed the cap is not sent and ends the run as
    blocked.

    When event_sink is given, each step phase emits one LoopEvent: observe,
    choose, field_text and act. Events hold no typed text and no confidence.
    A sink exception propagates; it is never swallowed.
    """
    steps = 0
    inert_steps = 0
    acted_on = None
    field_text_calls = 0
    history: list[ActionEntry] = []
    pending: tuple[Operation, str | None, str | None] | None = None

    def emit(step: int, kind: str, data: dict[str, Any]) -> None:
        if event_sink is not None:
            event_sink(LoopEvent(step=step, kind=kind, data=data))

    context = getattr(page, "context", None)
    known_pages: list[Any] = []
    if context is not None:
        present = getattr(context, "pages", ())
        if any(other is page for other in present):
            known_pages = list(present)
    new_tab = False

    def close_tab(other: Any) -> None:
        with suppress(PlaywrightError):
            other.close()

    def on_page(other: Any) -> None:
        nonlocal new_tab
        if other is page:
            return
        new_tab = True
        close_tab(other)

    listening = context is not None and callable(getattr(context, "on", None))
    if listening:
        context.on("page", on_page)

    def scan_new_tabs(*, wait_ms: int | None = None) -> bool:
        nonlocal new_tab
        # shortcut: a popup slower than the grace window escapes; raise or rework when browsers delay it.
        if wait_ms is not None and listening and not new_tab:
            with suppress(PlaywrightError):
                context.wait_for_event("page", timeout=wait_ms)
        if context is not None:
            present = getattr(context, "pages", ())
            if any(other is page for other in present):
                for other in present:
                    if other not in known_pages:
                        new_tab = True
                        close_tab(other)
        return new_tab

    def off_list() -> bool:
        live = getattr(page, "url", None)
        return isinstance(live, str) and not is_allowed(live, allowlist)

    def finish(result: LoopResult) -> LoopResult:
        if listening:
            context.remove_listener("page", on_page)
        if scan_new_tabs() or off_list():
            return LoopResult(
                state="blocked", steps=result.steps, reason=URL_BLOCKED_REASON
            )
        return result

    for _ in range(max_steps):
        steps += 1
        try:
            snapshot = observe(page)
        except PlaywrightError:
            emit(
                steps,
                "observe",
                {
                    "fingerprint": None,
                    "control_count": 0,
                    "page_changed": None,
                    "error": OBSERVE_FAILED_REASON,
                },
            )
            return finish(
                LoopResult(state="error", steps=steps, reason=OBSERVE_FAILED_REASON)
            )
        observed = snapshot.model_dump(exclude={"observation_id"})
        changed: bool | None = None
        if acted_on is not None:
            changed = observed != acted_on
            if pending is not None:
                operation, control_type, accessible_label = pending
                history.append(
                    ActionEntry(
                        operation=operation,
                        control_type=control_type,
                        accessible_label=accessible_label,
                        page_changed=changed,
                    )
                )
                pending = None
            if changed:
                inert_steps = 0
            else:
                inert_steps += 1
                if inert_steps >= max_inert_steps:
                    emit(
                        steps,
                        "observe",
                        {
                            "fingerprint": snapshot.fingerprint,
                            "control_count": len(snapshot.controls),
                            "page_changed": changed,
                        },
                    )
                    return finish(
                        LoopResult(state="blocked", steps=steps, reason=INERT_REASON)
                    )
            acted_on = None
        emit(
            steps,
            "observe",
            {
                "fingerprint": snapshot.fingerprint,
                "control_count": len(snapshot.controls),
                "page_changed": changed,
            },
        )
        if off_list() or scan_new_tabs():
            return finish(
                LoopResult(
                    state="blocked", steps=steps, reason=URL_BLOCKED_REASON
                )
            )
        try:
            decision = source.choose(snapshot, tuple(history))
        except DecisionError as error:
            emit(
                steps,
                "choose",
                {
                    "outcome": "error",
                    "kind": None,
                    "index": None,
                    "reason": str(error),
                },
            )
            return finish(
                LoopResult(state="error", steps=steps, reason=str(error))
            )
        emit(
            steps,
            "choose",
            {
                "outcome": "chosen",
                "kind": decision.kind,
                "index": decision.index,
                "reason": None,
            },
        )
        if decision.kind == "done":
            return finish(
                LoopResult(state="done", steps=steps, reason=SOURCE_DONE_REASON)
            )
        if decision.kind == "blocked":
            return finish(
                LoopResult(
                    state="blocked", steps=steps, reason=SOURCE_BLOCKED_REASON
                )
            )
        if (
            decision.kind == "fill"
            and decision.text is None
            and field_text is not None
        ):
            control = next(
                (c for c in snapshot.controls if c.index == decision.index),
                None,
            )
            if (
                control is not None
                and control.control_type == "text_input"
                and control.actionable
                and control.text_input_allowed
                and not label_blocked(control, blocklist)
            ):
                if (
                    max_field_text_calls is not None
                    and field_text_calls >= max_field_text_calls
                ):
                    emit(
                        steps,
                        "field_text",
                        {
                            "index": decision.index,
                            "outcome": "capped",
                            "reason": FIELD_TEXT_CAP_REASON,
                        },
                    )
                    return finish(
                        LoopResult(
                            state="blocked",
                            steps=steps,
                            reason=FIELD_TEXT_CAP_REASON,
                        )
                    )
                field_text_calls += 1
                try:
                    reply = field_text.write(
                        source.goal, control.accessible_label
                    )
                except FieldTextError:
                    emit(
                        steps,
                        "field_text",
                        {
                            "index": decision.index,
                            "outcome": "error",
                            "reason": HELPER_ERROR_REASON,
                        },
                    )
                    return finish(
                        LoopResult(
                            state="error", steps=steps, reason=HELPER_ERROR_REASON
                        )
                    )
                try:
                    text = validate_reply(reply)
                except FieldTextError as error:
                    emit(
                        steps,
                        "field_text",
                        {
                            "index": decision.index,
                            "outcome": "error",
                            "reason": str(error),
                        },
                    )
                    return finish(
                        LoopResult(state="error", steps=steps, reason=str(error))
                    )
                if text is None:
                    emit(
                        steps,
                        "field_text",
                        {
                            "index": decision.index,
                            "outcome": "none",
                            "reason": None,
                        },
                    )
                    return finish(
                        LoopResult(
                            state="blocked", steps=steps, reason=EMPTY_TEXT_REASON
                        )
                    )
                emit(
                    steps,
                    "field_text",
                    {
                        "index": decision.index,
                        "outcome": "text",
                        "reason": None,
                    },
                )
                decision = decision.model_copy(update={"text": text})
        result = guarded_act(
            page,
            snapshot,
            decision.index,
            decision.kind,
            blocklist=blocklist,
            allowlist=allowlist,
            text=decision.text,
            wanted=decision.wanted,
        )
        if result.status == "stale":
            emit(
                steps,
                "act",
                {
                    "kind": decision.kind,
                    "index": decision.index,
                    "status": "stale",
                    "reason": result.reason,
                    "inert_count": inert_steps,
                },
            )
            inert_steps = 0
            if scan_new_tabs():
                return finish(
                    LoopResult(
                        state="blocked", steps=steps, reason=URL_BLOCKED_REASON
                    )
                )
            continue
        if result.status == "done":
            emit(
                steps,
                "act",
                {
                    "kind": decision.kind,
                    "index": decision.index,
                    "status": "done",
                    "reason": None,
                    "inert_count": inert_steps,
                },
            )
            acted_on = observed
            control = next(
                (c for c in snapshot.controls if c.index == decision.index),
                None,
            )
            pending = (
                _operation(decision),
                control.control_type if control is not None else None,
                control.accessible_label if control is not None else None,
            )
            if scan_new_tabs(
                wait_ms=(
                    NEW_TAB_GRACE_MS
                    if decision.kind in ("click", "set_checked")
                    else None
                )
            ):
                return finish(
                    LoopResult(
                        state="blocked", steps=steps, reason=URL_BLOCKED_REASON
                    )
                )
            continue
        emit(
            steps,
            "act",
            {
                "kind": decision.kind,
                "index": decision.index,
                "status": result.status,
                "reason": result.reason,
                "inert_count": inert_steps,
            },
        )
        if scan_new_tabs(
            wait_ms=(
                NEW_TAB_GRACE_MS
                if result.status == "error"
                and decision.kind in ("click", "set_checked")
                else None
            )
        ):
            return finish(
                LoopResult(
                    state="blocked", steps=steps, reason=URL_BLOCKED_REASON
                )
            )
        if result.status == "blocked":
            return finish(
                LoopResult(state="blocked", steps=steps, reason=result.reason)
            )
        return finish(
            LoopResult(state="error", steps=steps, reason=result.reason)
        )
    return finish(
        LoopResult(state="blocked", steps=steps, reason=STEP_LIMIT_REASON)
    )
