# Browser Actions Specification: First Slices

This document specifies browser actions for TypedBrowse. It is separate from
`docs/snapshot-spec-milestone1.md`, which stays the source of record for the
snapshot. All twelve sections are written. The `read_controls` refactor of
section 4, the `observe()` read-only change, the click action (slice a) and the
`set_checked` action (slice b) are built. **Read from the code (2026-12-16)**

**Labels used throughout:** every statement below is marked **Owner decision
(2026-12-05)**, **Owner decision (2026-12-06)**, **Proposed (needs owner
decision)**, **Read from the code (date given where used)**, **Measured (date
given where used)** or **Unknown**. **Read from the code (date given where
used)** marks a fact about the repository as read from its files on that date;
it is not a decision and not a proposal. **Measured (date given where used)**
marks a behaviour observed by running a probe or a test on local fixtures, with
the owner's terminal output as the evidence; it holds only for the Playwright
and Chromium versions recorded with it.

As of 2026-12-18, the `fill` action (slice c) is also built, in
`src/typed_browse/actions.py`. The sentence above that names only slices (a)
and (b) was true on 2026-12-16 and stays as history. **Read from the code
(2026-12-18)**

## 1. Scope

Browser actions are not built. **Owner decision (2026-12-05)**

Of this document, only the `read_controls` refactor and the `observe()`
read-only change are implemented. **Read from the code (2026-12-08)**

The only code under `src/typed_browse/` today is the snapshot model, the
fingerprint, the text normalizer and `observe()`, and every other module under
it is an empty package file. **Read from the code (2026-12-05)**

As of 2026-12-10, `src/typed_browse/actions.py` exists and holds the click
action of slice (a), built in PR #51. The three statements above were true on
their dates and are now partly out of date: the module is no longer empty, and
`click` is implemented. `act`, `set_checked` and `fill` are not built.
**Read from the code (2026-12-10)**

As of 2026-12-16, `set_checked` of slice (b) is also built, in PR #53
(`1729a1f`). `act` and `fill` are not built. The sentence above that lists
`set_checked` as not built is out of date. **Read from the code (2026-12-16)**

The first slices are `click` on a link, a button and a checkbox, and `fill`
on a text input. `select`, `scroll` and `wait` are not in the first slices.
**Owner decision (2026-12-05)**

The slices are ordered, each on its own branch, tests first, with its own
fixture: (a) click effects, (b) checkbox rules, (c) fill, (d) stale page,
(e) not actionable and blocked. **Owner decision (2026-12-05)**

Ruling: `click` on a checkbox returns `not_actionable`, so `set_checked` is
the only way to change a checkbox. The first-slices wording "click on a
checkbox" is therefore served by `set_checked`, not by `click`. **Owner
decision (2026-12-05)**

Out of scope: policy contents, the verifier, replay, and any Jev or Groq
code. **Owner decision (2026-12-05)**

## 2. Inputs

The executor never takes selectors, coordinates or scripts. **Owner decision
(2026-12-05)**

The executor takes only a fingerprint, an index, an action kind, optional text
and an optional boolean. **Owner decision (2026-12-06)**

The action kinds are `click`, `set_checked` and `fill`. `set_checked` carries
one wanted boolean. `fill` carries the text. **Owner decision (2026-12-06)**

`act` is a plain function that never retries. The exact signature shape is left
to the implementation plan. **Owner decision (2026-12-06)**

Status (2026-12-16): slice (a) exposes
`click(page, fingerprint, index, timeout_ms=DEFAULT_ACTION_TIMEOUT_MS)` and a
private `_click_handle(handle, timeout_ms)`; slice (b) adds
`set_checked(page, fingerprint, index, wanted=None,
timeout_ms=DEFAULT_ACTION_TIMEOUT_MS)` and a private `_set_checked_handle`.
Neither uses `fingerprint` yet; the comparison belongs to slice (d). `act` is
not built. **Read from the code (2026-12-16)**

The public name is `click`, and `act` comes later as the dispatcher. Slice (a)
is strict: a fresh read, then `handles[index]`, then the click, then error
mapping. The fingerprint comparison, `bad_index`, the type and disabled checks
and a failing fresh read belong to slices (d) and (e). **Owner decision
(2026-12-10)**

## 3. ActionResult

`ActionResult` is a typed result with the statuses `done`, `stale`,
`not_actionable`, `bad_index`, `blocked` and `error`, in
`src/typed_browse/actions.py`. That module now exists. **Read from the code
(2026-12-10)** `act` is never retried. **Owner decision (2026-12-05)**

Ruling: the policy layer wraps `act` and is the only producer of `blocked`.
The executor never returns `blocked`. The status exists in the type so the
wrapper can use it, and the executor test cases never expect it. **Owner
decision (2026-12-05)**

Per status, what it means and which layer produces it. **Owner decision
(2026-12-06)**
- `done`: the action ran and the browser reported no failure. Executor.
- `stale`: the fresh fingerprint differs from the one passed in, or the live
  node was detached after the read (section 5). Executor.
- `bad_index`: the index is outside 0 to `control_count` minus 1 of the
  fresh read. Executor.
- `not_actionable`: the control exists but is disabled, or the action is not
  allowed for its control type. Executor.
- `blocked`: refused by policy before the action ran. Policy wrapper only.
- `error`: an invalid input combination, or any other failure: a timeout, a lost
  execution context, or a checkbox that did not change. Executor.

The result is the status plus a short reason string, and nothing else for the
first slices. The field set is revisited when the loop's use of results is
designed. **Owner decision (2026-12-06)**

Status (2026-12-16): `ActionResult` is a strict pydantic model. `status` is a
`Literal` of exactly the six values above, `reason` is a `str`, and the model
sets `extra="forbid"` and `strict=True`. The type holds all six values; the
policy wrapper is the only producer of `blocked`, and neither `click` nor
`set_checked` returns it. Slice (a) returns no `not_actionable` or `bad_index`,
and slice (b) neither; those wait for slices (d) and (e). Slice (b) can return
`stale`, but only by matching the detached message in the error mapping
(section 9); the stale check of slice (d) is not built. **Read from the code
(2026-12-16)**

## 4. The shared read

An index resolves to a live node by re-running the shared selection and
hidden filter and taking the Nth kept element. This needs a small refactor to
share the selection code. **Owner decision (2026-12-05)**

The re-run is the fresh read taken when `act` is called, and that one read
supplies both the fingerprint for the section 5 comparison and the live nodes,
so there is no second read. **Owner decision (2026-12-06)**

What the code does today, read from `src/typed_browse/browser/observe.py` at
`3cccd6a`: the page-side script runs once, through `page.evaluate_handle`, and
calls `querySelectorAll` once. It selects `a[href]`, `button`,
`input:not([type])`, `input[type="text" i]`, `input[type="search" i]`,
`input[type="checkbox" i]` and `input[type="submit" i]`, so links, buttons,
text inputs, checkboxes and submit inputs only. It returns the title, the body
text, `meta` (one plain record per selected node) and `elements` (the same
nodes, in the same order). The hidden filter and the index assignment happen in
Python after that, in one loop over `meta`: an element is dropped when
`element["display"] == "none" or element["visibility"] == "hidden"`, and the
index is `len(controls)` at the moment of the append. For each kept element the
loop also takes its live node from `elements`, so the nodes line up with the
indexes. `read_controls(page)` returns the Snapshot and that list of nodes.
`observe(page)` calls it, disposes the nodes and returns only the Snapshot.
**Read from the code (2026-12-07)**

The refactor introduces one shared read, named `read_controls`, in the browser
package. It does one page-side pass and returns the Snapshot together with a
way to reach each kept control's live node. `observe()` becomes a thin caller
that returns only the Snapshot, with no change in behaviour. The existing 87
tests are the safety net for that refactor, which must be its own slice, on
its own branch, before any action code. Implementation order: the refactor,
then the `observe()` read-only change on its own branch, then slices (a) to (e).
**Owner decision (2026-12-06)**

Status (2026-12-07): the `read_controls` refactor is built and merged in PR #47
(`3cccd6a`), with its alignment test in `tests/test_read_controls.py`.
`observe()` returns the same Snapshot as before. **Read from the code
(2026-12-07)**

**Measured (2026-12-07)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: on `hidden_input_case.html`, `read_controls` returned
two handles for two controls. Handle 0 had id `name` and handle 1 was a
`BUTTON` reading `Continue`, so the hidden button and the invisible link before
it did not shift the alignment. Both handles still answered `evaluate` calls
after the root handle and the `elements` handle were disposed. On the four
fixtures in `tests/fixtures`, the output of `observe()` and of
`read_controls(page)[0]` was byte-identical to the output of the code before the
refactor. Not measured: a control with a hidden ancestor, a covered control,
handle behaviour after a navigation, and the cost of the extra round trips each
read now makes. This holds only for those versions, on local file pages.

The stale check and the resolution use one read, not two. Two reads leave a
window where the page can change between them; a single read removes that
window but not the window between the read and the action. **Owner decision
(2026-12-05)**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: `observe()` listed a button whose ancestor has
`display: none`, as a control with `disabled` false and `visible` true, and a
click on a handle to that button ran to the probe's timeout and raised
`TimeoutError`, whose call log says `- element is not visible`. This holds only
for those versions, on local file pages.

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: a text input inside a form, with its `for` label
placed outside that form, reported one associated label reading "Outside
label", and `observe()` reported `accessible_label` "Outside label" for it;
the input wrapped by its own label inside a form reported one associated label
reading "Wrapped label " and `observe()` reported "Wrapped label". This holds
only for those versions, on local file pages.

`act` inherits the hidden-ancestor gap for the offline fixture slices. A
hidden-ancestor fixture and its fix are a hard prerequisite before any
real-website run, and when the fix lands in the shared code, `observe()` and
`act` get it together. **Owner decision (2026-12-05)**

## 5. Stale check and the window after the read

Stale check first: take the fresh read, compare its fingerprint with the one
passed in, return `stale` and do nothing on a mismatch. **Owner decision
(2026-12-05)**

What the fingerprint covers, read from
`src/typed_browse/browser/fingerprint.py`: the hashed text is `[url,
[[control_type, accessible_label, disabled], ...]]`, built in index order,
dumped with `separators=(",", ":")` and `ensure_ascii=False`, encoded UTF-8,
hashed with SHA-256 and prefixed `sha256:`. It covers the page URL and each
control's type, label and disabled flag. It does not cover current values or
checked state. **Read from the code (2026-12-05)**

Consequence for `set_checked`: a page whose only change is a checkbox's
checked state keeps the same fingerprint, so a stale check alone cannot detect
that change. Section 7 decides how. **Owner decision (2026-12-06)**

For the window after the read: if the live node is detached when the action
runs, return `stale`; any other failure or timeout from the browser returns
`error`; no retry in either case. After a timeout it is Unknown whether the
action took effect, and the result must not claim it did not. **Owner
decision (2026-12-06)**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: a click on a button covered by an overlay ran to
the probe's timeout; read straight after it, the button's click counter was
still 0, as it was before the click, and the fingerprint was equal. This is
one click, read once. This holds only for those versions, on local file
pages.

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: a click on a control inside a hidden ancestor, a
click on a disabled button, a fill on a disabled text input, and a click on a
button covered by an overlay each ran to the probe's timeout and raised
`TimeoutError`; the call logs say `- element is not visible`, `- element is not
enabled`, `- element is not enabled`, and
`- <div id="p7_overlay"></div> intercepts pointer events`. Logs were captured
only up to the first twelve lines of each message. Handles came from literal
selectors written for the probe, because the shared read does not exist yet, and
no aborted request was recorded in any case. That count is a zero, not proof
that the probe's request route fires for `file:` URLs. This holds only for
those versions, on local file pages.

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: after the element was removed with a page script, the
`isConnected` read on the held handle returned false, and a click on that handle
raised `Error` with the message `ElementHandle.click: Element is not attached to
the DOM`; after a reload, a click on a handle held from before the reload raised
the same error class and the same message, and the `isConnected` read after that
click raised `Error: ElementHandle.evaluate: Execution context was destroyed,
most likely because of a navigation`, so that read raised and nothing is
recorded about whether the handle was still connected. This holds only for
those versions, on local file pages.

## 6. Click, and which action fits which control

`click` is allowed on a link and a button. **Owner decision (2026-12-05)**

`click` on a checkbox returns `not_actionable`, so `set_checked` is the only way
to change a checkbox. **Owner decision (2026-12-05)**

The stale check runs before the action, and policy lives outside the executor.
**Owner decision (2026-12-05)**

Action kind against control type. **Owner decision (2026-12-06)**

| Action kind | Allowed control types |
|---|---|
| `click` | `link`, `button` |
| `set_checked` | `checkbox` |
| `fill` | `text_input` |

Any other pairing returns `not_actionable` with a reason, and a disabled control
returns `not_actionable` for every kind. **Owner decision (2026-12-06)**

Which fresh-read fields decide that, from `src/typed_browse/browser/observe.py`:
`disabled` is the element's own `disabled` property compared with `true`;
`actionable` is `not disabled`; `text_input_allowed` is
`control_type == "text_input" and not disabled`; `current_value` is the value
for a text input, the string "checked" or "unchecked" for a checkbox, and null
otherwise. **Read from the code (2026-12-05)**

The table above is decided by `control_type` together with those fields, taken
from the fresh read, not from a Playwright timeout and not from a failed
interaction. **Owner decision (2026-12-06)**

Input validation comes first, before the fresh read, because it needs no
browser: an input combination that the action kind does not take returns `error`
(section 8). Then take the fresh read, then the stale check, then `bad_index`,
then `not_actionable`, then the action. Taking input validation before the fresh
read is an interpretation of the owner decision that the stale check comes first
(section 5): validation does not touch the page, so it cannot act on a stale
one. **Owner decision (2026-12-06)**

If the fresh read itself fails, the result is `error`, and section 9 maps the
failures. **Proposed (needs owner decision)**, because how `observe()` fails is
Unknown.

Stale comes before `bad_index` because a stale index can point at a control the
caller did not mean, so the index is not meaningful until the fingerprint
matches. **Owner decision (2026-12-06)**

`done` after a click means the click was dispatched without a browser failure.
It does not mean the page changed, and it does not mean the goal was met; the
next read and the independent verifier judge effects. **Owner decision
(2026-12-06)**

A submit input is indexed as `button`, because `_control_type` in
`src/typed_browse/browser/observe.py` maps a lowercased type attribute of
"submit" to `button`, so the table above permits clicking it. **Read from the
code (2026-12-05)**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: one link matched the fragment selector, with `href`
`#about`; clicking it took the URL to that address plus `#about`, left the link
handle connected, and left the fingerprint not equal before and after. Clicking
the submit input took the URL to the same address plus `?probe=Probe+submit`,
the wait for the load state returned without raising, and the fingerprint was
not equal before and after; the `isConnected` read on the submit handle
afterwards raised `Error: ElementHandle.evaluate: Execution context was
destroyed, most likely because of a navigation`, so that read raised and
nothing is recorded about whether the handle was still connected. This holds
only for those versions, on local file pages.

## 7. set_checked

`set_checked` reads the live checked state of the resolved node. If it already
equals the wanted state, nothing is clicked and the result is `done` with a
reason that says the box was already set. If it differs, exactly one change is
made, and the end state must equal the wanted state or the result is `error`.
If the end state still differs after a change was made, the reason must say a
change was attempted and must not claim nothing happened (section 5). **Owner
decision (2026-12-06)**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: the handles carried `check`, `uncheck`,
`set_checked` and `is_checked`; a check on a box that started unchecked set the
checked state and moved its counter by one, and a check on a box that started
checked left the state checked and the counter unmoved; `set_checked` with true
from an unchecked state set the checked state and moved the counter by one;
`uncheck` cleared the state and moved the counter by one; a plain click toggled
the state. On a box whose click handler prevents the change, the counter moved
on every click while the checked state never changed, and `check` and
`set_checked` with true each raised `Error: ElementHandle.check: Clicking the
checkbox did not change its state` and `Error: ElementHandle.set_checked:
Clicking the checkbox did not change its state`, while `uncheck` and a plain
click raised nothing. This holds only for those versions, on local file pages.

**Measured (2026-12-16)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file page, one run: on the box whose click handler calls
`preventDefault`, with the handle taken from `query_selector` and a 1,000 ms
timeout, `is_checked()` returned a bool, false before and after;
`set_checked(true)` raised `Error` with the message `ElementHandle.set_checked:
Clicking the checkbox did not change its state` plus a call log, and the box's
counter read `1`. On a detached handle, `is_checked()` raised `Error` with the
message `ElementHandle.is_checked: Element is not attached to the DOM` plus a
call log. This holds only for those versions, on local file pages, and the
bool is not generalised beyond that box.

Section 5 left open how `set_checked` handles the fingerprint gap on checked
state. It resolves for a checkbox's end state, because `set_checked` is
idempotent in the wanted state: the box is read, changed only if it differs, and
confirmed to equal the wanted state. A stale check cannot see another actor's
change to checked state, but the executor's own read and end-state check cover
the outcome it reports. **Owner decision (2026-12-06)**

What Jev can see of checked state, from `src/typed_browse/browser/observe.py`:
`current_value` for a checkbox is the string "checked" or "unchecked", derived
from the node's `checked` property, so the snapshot carries the live checked
state at observation time. **Read from the code (2026-12-05)**

Unknown, recorded: how the wanted boolean for `set_checked` is chosen. It
depends on the Jev contract, which is Unknown; this spec only takes the boolean
as an input. **Unknown**

CLAUDE.md ends a run after repeated inert actions, which it describes as
non-wait actions with no page change. **Read from the code (2026-12-05)**

Unknown, recorded: how a loop should measure page change is still an open item
for the loop design. The measurement below shows the fingerprint is unchanged
after a fill and after a check, so an unchanged fingerprint does not by itself
show that those actions did nothing. This spec does not solve it. **Unknown**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: the fingerprint was equal before and after a fill on
a text input, and equal before and after a check on a checkbox, while the
snapshot taken after each action reported the new `current_value`, `probe new
text` after the fill and `checked` after the check; the fingerprint was not
equal before and after the fragment-link click, whose URL changed. This holds
only for those versions, on local file pages.

## 8. fill

`fill` replaces the text of the field. **Owner decision (2026-12-05)**

The 2,000-character cap stays in `field_text`, in `llm/`, outside the executor.
**Owner decision (2026-12-05)**

The executor enforces no length cap, so no executor test case covers the cap.
**Proposed (needs owner decision)**

`fill` is allowed only when `control_type` is `text_input` and
`text_input_allowed` is true; otherwise the result is `not_actionable`.
**Owner decision (2026-12-06)**

`fill` with the text missing returns `error` with a reason. A text supplied with
`click` or `set_checked`, and a boolean supplied with `click` or `fill`, also
return `error` with a reason. **Owner decision (2026-12-06)**

An empty string is a valid text and clears the field. **Owner decision
(2026-12-06)**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: filling a text input that held `start value` with
`probe new text` left the value reading `probe new text`, and filling it with an
empty string left the value reading empty, both read straight from the page.
This holds only for those versions, on local file pages.

`act` does not read the value back after filling. This differs from
`set_checked`, which confirms its end state (section 7); the difference is
deliberate. **Owner decision (2026-12-06)**

The result's reason string never contains the filled text. **Owner decision
(2026-12-06)**

As of 2026-12-05, `text_input_allowed` did not consider the `readonly`
attribute: `src/typed_browse/browser/observe.py` read only the `disabled`
property, so a read-only text input was reported as allowed. **Read from the
code (2026-12-05)**

As of 2026-12-08, `observe()` also reads the read-only state of an input in its
page script, so a read-only text input is reported as `text_input_allowed`
false with `actionable` still true. The report is built; `fill` is not built
(slice (c)), and `src/typed_browse/actions.py` now exists with `click` only.
**Read from the code (2026-12-10)**

A read-only text input will be reported as `text_input_allowed` false, so `fill`
on it returns `not_actionable` with no timeout. It is its own branch, after the
`read_controls` refactor, written test first. **Owner decision (2026-12-06)**

**Measured (2026-12-06)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: a fill on a text input carrying `readonly` ran to the
probe's timeout and raised `TimeoutError`, whose call log says `- element is not
editable`, and the value afterwards still read `read only`. The log was captured
only up to the first twelve lines of the message. This holds only for those
versions, on local file pages.

As of 2026-12-18, `fill` and its private helper `_fill_handle` are built in
slice (c) in `src/typed_browse/actions.py`. The action covers only what
`set_checked` does today: input validation, a fresh `read_controls`, and
string-keyed error mapping. A missing or non-string text returns `error`
before the page is read; an empty string is a valid text and clears the
field. The reason for non-string text is the inline literal "a text value
is required"; it is current behaviour, not an owner decision. Every reason
is a fixed string literal, so the reason never contains the text. `fill`
does not read the value back, per the decision above. The earlier
statements above that `fill` is not built were true on their dates and are
now out of date. **Read from the code (2026-12-18)**

As of 2026-12-18, three fill behaviours are **Unknown**: `fill` on a
detached node, where the `stale` branch copies the `click` message check on
the assumption that the same Playwright message applies; `fill` on a
non-text control; and the executor's outcome on a read-only input, where the
measured paragraph above recorded a raw call that bypasses the read-field
check. **Unknown**

## 9. Error mapping

Which failures map to `stale` and which to `error`. **Owner decision
(2026-12-06)**

The mapping follows the decision in section 5: a detached node returns `stale`,
and any other failure or timeout from the browser returns `error`, with no
retry. The fingerprint comparison is not mapped here, because section 5 already
decides it, so this section quotes that decision instead of restating it.
**Owner decision (2026-12-06)**

Per measured failure, and the mapping each would take. **Owner decision
(2026-12-06)**
- `TimeoutError`: raised by a click on the control inside a hidden ancestor,
  by a fill on the read-only text input, and by a click on the button covered by
  the overlay. The measured paragraph in section 5 holds the raw hidden-ancestor
  and covered calls, and the measured paragraph in section 8 holds the read-only
  one. It maps to `error`. A disabled control returns `not_actionable` from the
  fresh read (section 6), so a disabled timeout can be reached only if the
  control became disabled after the read; if that happens, the mapping is
  `error`.
- Plain `Error`, message `ElementHandle.click: Element is not attached to the
  DOM`: raised by a click on a handle whose element was removed, and by a click
  on a handle held from before a reload. The measured paragraph in section 5
  holds this. It maps to `stale`.
- Plain `Error`, message ending `did not change its state`: raised by `check`
  and by `set_checked` with true on the box whose click handler prevents the
  change. The measured paragraph in section 7 holds this. It maps to `error`.
- Plain `Error`, message `Execution context was destroyed, most likely because
  of a navigation`: raised by the connectedness read after the submit click and
  after the reload. The measured paragraphs in sections 5 and 6 hold this.
  It maps to `error`, because the read raised instead of returning, so nothing
  is known about the node.
- A fingerprint that differs from the one passed in: returns `stale` before any
  node is resolved or acted on. **Owner decision (2026-12-05)**, quoted from
  section 5.

How a failing `observe()` fails stays Unknown: section 6 proposes `error` for
it and says this section maps the failures, and no measured paragraph records
`observe()` itself failing. **Unknown**

Two of these failures share one error class. In the recorded cases the
detached-node failure and the prevented-checkbox failure are both plain `Error`,
so no error class separates them. Their messages differ, and that difference is
what the message-matching option below relies on. **Measured (2026-12-06)**,
held by the measured paragraphs in sections 5 and 7.

The mapping matches the message text: `Element is not attached to the DOM` maps
to `stale` and `did not change its state` maps to `error`, with no connectedness
pre-check. Cases A5 and A6 pin those messages, so a Playwright rewording
fails a test loudly. B4 pins no message text: the B4 test asserts status
error, that `already set` is absent from the reason and `attempted` is
present, and that the counter reads `1` and the state reads `unchecked`
(section 11). A Playwright error whose text matches neither string returns
`error` with reason "the change failed". A timeout returns `error` with
reason "the change timed out". In `src/typed_browse/actions.py`, the
timeout branch of `_set_checked_handle` comes before the `PlaywrightError`
branch; neither reason contains `attempted`, unlike `_NOT_TAKEN_REASON`.
A reworded Playwright error therefore returns "the change failed", so B4
fails only if the run takes the path where Playwright raises. On the
end-state guard path no Playwright error is raised, so the wording is
irrelevant. **Read from the code (2026-12-16)** Which path a B4 run takes
is **Unknown (2026-12-16)**.
There is no retry on any mapped failure, and no live
pre-check for the hidden ancestor or the covered control for now. **Owner
decision (2026-12-06)**

Where the B4 reason text comes from. **Read from the code (2026-12-16)**
In `src/typed_browse/actions.py`, `_NOT_TAKEN_REASON` is the string "the
change was attempted and did not take". `_set_checked_handle` returns it on
two paths: when a Playwright error contains the text `did not change its
state`, and when the end-state re-read still differs from the wanted state
after `handle.set_checked` returned without raising. The Playwright message
is matched, not copied, so B4's reason text is this one constant on either
path. B4 asserts `status == "error"`, that `already set` is absent from the
reason, that `attempted` is present, that the counter reads `1` and that the
state reads `unchecked`; it does not assert the full reason, so it cannot
tell which path wrote it. Which path B4 takes in a test run, and whether any
test reaches the end-state guard, is **Unknown (2026-12-16)**: the probe in
section 7 shows `set_checked` raising on that box, which points to the
message match, but no test run or coverage run recorded it.

What the mapping costs. **Owner decision (2026-12-06)**
A disabled control is covered by the section 6 rule, which returns
`not_actionable` from the fresh read, so it costs no timeout. The read-only
input stops costing one once the `observe()` change lands, because it then
returns `not_actionable` too. The hidden ancestor and the covered control still
cost a full timeout each, because the read's fields describe neither and no live
pre-check is added for now.

The `observe()` change has landed, so the read reports a read-only text input as
not allowed. **Read from the code (2026-12-08)**

The action timeout is a configuration value. No default is named in this spec.
Its value is chosen in the plan for the first implementation slice, and tests
use a short value. **Owner decision (2026-12-06)**

The default is now named, and this paragraph supersedes the sentence above that
says none is named; that sentence was true on 2026-12-06 and stays as history.
The production default is `DEFAULT_ACTION_TIMEOUT_MS = 10_000` milliseconds, a
module constant in `src/typed_browse/actions.py`, passed as the parameter
`timeout_ms`. Tests pass their own value: 1,000 ms in `tests/test_actions.py`.
**Owner decision (2026-12-10)**

**Measured (2026-12-10)**, Playwright 1.63.0, Chromium 153.0.8010.12, Python
3.14.10, local file pages: Playwright's `TimeoutError` is a subclass of its
`Error` (the MRO was printed and `issubclass` returned True). A1 to A6 pass. A5
and A6 returned `stale` through the match on the text `Element is not attached
to the DOM`. Disposing the handles after the submit click (A2) and after the
reload (A6) raised nothing in those runs. A3 and A4 each returned `error` with
a 1,000 ms timeout and took 1.16 s and 1.18 s in one run.

As of 2026-12-10, `click` does not guard its input: it accepts `fingerprint`
and does not use it; an out-of-range index raises `IndexError`; a negative
index picks from the end; a failing fresh read propagates uncaught; and the
hidden-ancestor control is still indexed, so A4 costs a full timeout. The
`click` docstring states the first four of these and defers the
fingerprint comparison to slice (d). **Read from the code (2026-12-10)**

Whether a timed-out click took effect is recorded by no run. **Unknown**

## 10. Playwright probe plan

The probe measured the Unknown statements in sections 4 to 8 that a browser
could settle, and sections 9 and 11 are written from that measured behaviour.
It decides nothing by itself. **Proposed (needs owner decision)**

Rules for the probe. **Proposed (needs owner decision)**
- The probe script and its fixtures live in a scratch folder outside the
  repository, are not committed, and only the results are recorded in this
  spec.
- Offline: local file URLs only, no real website, no network.
- One file per prompt, so the fixture and the script are separate tasks.
- The owner runs the script and pastes the full terminal output. Results enter
  this spec as Measured only from that pasted output; anything else stays
  Unknown.
- Every probe case is wrapped so that a failure is recorded, not fatal: it
  records the exception class name and the message up to twelve lines in all.
- Every probe case records the elapsed milliseconds, and no case is retried.
- The probe uses short explicit timeouts. Those timeouts are probe settings,
  not proposals, and must not be copied into the spec as values.
- The run records the date, the Python version, the installed Playwright
  package version and the Chromium version reported by the browser.

The cases. Each case gives its ID, the question, what is recorded, and which
Unknown or proposal it informs. **Proposed (needs owner decision)**
- P1. Hidden ancestor, observation. Whether a control inside an ancestor with
  `display: none` is listed by `observe()`. Record the control count and the
  labels. Informs the measured paragraph in section 4.
- P2. Hidden ancestor, action. Click a handle to that control with a short
  timeout. Record whether it succeeded, or the exception. Informs the measured
  paragraph in section 4 and the check order in section 6.
- P3. Label across a form boundary. A text input in a form, labelled by a
  `for` attribute label outside that form; and one wrapped by its own label
  inside the form. Record `accessible_label` from `observe()` and whether
  `element.labels` is non-empty. Informs the measured paragraph in section 4.
- P4. Fragment link. Click the link with a fragment `href` on `basic_page`.
  Record the URL before and after, the fingerprint before and after, and
  whether the earlier handles are still connected. Informs the measured
  paragraph in section 6.
- P5. Submit input. Click a submit input in a small form with a local target.
  Record the URL before and after, the fingerprint before and after, and
  whether the earlier handles are still connected. Informs the measured
  paragraph in section 6.
- P6. Disabled control. Click a disabled button and fill a disabled text input,
  each with a short timeout. Record the exception and the elapsed time.
  Informs the section 6 proposal that disabled is decided from the read, not
  from a timeout.
- P7. Covered control. Click a button covered by an overlay that intercepts
  pointer events, with a short timeout. Record the exception, the elapsed time
  and the fingerprint after the timeout, the last so that the case also shows
  whether a timed-out click took effect. Informs the measured paragraph in
  section 5, the Unknown on a timed-out action, and section 9.
- P8. Detached node. Hold a handle, remove its element from the page, then
  click the handle; separately, reload the page and click an old handle.
  Record the exception class and the first message line for each. Informs the
  section 5 proposal that a detached node returns `stale`, and section 9.
- P9. Checked-state mechanics. For a checkbox: unchecked to checked, already
  checked asked to be checked (record whether a click event fired, using a
  counter in the page), and checked to unchecked; and for a checkbox whose
  click handler prevents the change, record what happens. Try the Playwright
  checked-state methods on a handle and record any `AttributeError` instead of
  assuming a method exists. Informs the measured paragraph in section 7 and the
  end-state error rule.
- P10. Fill semantics. On a text input that already has a value, fill with new
  text, then fill with an empty string; record the value read back each time.
  Informs the section 8 proposals that `fill` replaces the text and that an
  empty string clears the field.
- P11. Read-only input. Fill a read-only text input with a short timeout.
  Record the exception, the elapsed time and the value afterwards. Informs the
  measured paragraph in section 8.
- P12. Fingerprint inertness. Record the `observe()` fingerprint before and
  after a fill, after a check, and after the fragment-link click of P4.
  Informs the section 7 Unknown on page change as seen by a loop.

Not covered. **Proposed (needs owner decision)**
Real websites, timing under load, other browsers, concurrent pages, and the Jev
contract. The wanted boolean for `set_checked` cannot be probed and stays
Unknown.

Each case that was run is recorded in the section it informs, with the Measured
label and the date, and the matching Unknown statement was removed or narrowed
in the same edit. **Proposed (needs owner decision)**

## 11. Fixtures and numbered test cases

The offline fixtures and the numbered executor cases, grouped by slice. Each
case names its fixture, its setup, its call, the status and reason expected, and
the measured paragraph it rests on, or says that it rests on a Proposed or
Unknown item instead. Expectations are owner decisions unless a case says
otherwise. **Owner decision (2026-12-06)**

Fixtures. **Proposed (needs owner decision)**
- Seven fixtures are committed under `tests/fixtures/`. The directory is the
  list; this section does not enumerate it. **Read from the code (2026-12-16)**
- `click_effects_page.html` is committed under `tests/fixtures/`, in the slice
  that needs it. New fixtures are committed in the slice that needs them.
  **Owner decision (2026-12-10)**
- New, to be written in the slice that needs it and not committed: a probe page
  carrying the covered control, the read-only input, the removable button, the
  checkboxes with click counters, the local submit form and the hidden ancestor.
  Cases below that use it say so.
  As of 2026-12-10, its "not committed" is superseded by the decision above, and
  the covered control, the removable button, the local submit form and the
  hidden ancestor are in the committed `click_effects_page.html`. **Read from
  the code (2026-12-10)**
- Prerequisite, already decided in section 4: a hidden-ancestor fixture and its
  fix are a hard prerequisite before any real-website run, and when the fix
  lands in the shared code, `observe()` and `act` get it together. **Owner
  decision (2026-12-05)**, quoted from section 4.

Slice (a), click effects. **Owner decision (2026-12-06)**
- A1. Fixture `basic_page.html`. Setup: one link with a fragment `href`. Call:
  `click` on its index. Expected: `done`, because the click was dispatched with
  no browser failure; the URL changes and a later read judges the effect. Rests
  on the measured paragraph in section 6.
- A2. Fixture: new, written in this slice, a local submit form. Setup: a submit
  input whose form action is that same page. Call: `click` on its index.
  Expected: `done`, for the same reason; the URL gains the form's query string.
  Rests on the measured paragraph in section 6.
- A3. Fixture: new, written in this slice, the covered control. Setup: an
  overlay over the button. Call: `click` on its index. Expected: `error`,
  because the click ran to the timeout and raised `TimeoutError`. Rests on the
  measured paragraph in section 5.
- A4. Fixture: new, written in this slice, the hidden ancestor. Setup: a button
  inside an ancestor with `display: none`. Call: `click` on its index. Expected:
  `error`, because the click ran to the timeout and raised `TimeoutError`. This
  expectation holds only until the hidden-ancestor fix required by section 4
  lands; after the fix the control is no longer indexed, and this case must be
  rewritten. Rests on the measured paragraph in section 5.
- A5. Fixture: new, written in this slice, the removable button. Setup: the
  element removed after the read. Call: `click` on the held handle. Expected:
  `stale`, per section 5's decision for a detached node. This case also pins the
  `Element is not attached to the DOM` message that section 9 matches. Rests on
  the measured paragraph in section 5.
- A6. Fixture: new, written in this slice, the removable button. Setup: the page
  reloaded after the read. Call: `click` on the held handle. Expected: `stale`,
  per section 5's decision for a detached node. This case also pins the
  `Element is not attached to the DOM` message that section 9 matches. Rests on
  the measured paragraph in section 5.

Status (2026-12-10): slice (a) is built in PR #51, with its tests in
`tests/test_actions.py`. The fixtures that cases A2 to A6 call new are all in
one committed file, `tests/fixtures/click_effects_page.html`. A1 to A4 call
`click`. A5 and A6 call the private `_click_handle(handle, timeout_ms)` on a
held handle, not `click`, although the cases above say `click`. They do not
cover the public path, and a refactor of that seam breaks them.
**Read from the code (2026-12-10)**

Status (2026-12-16): slice (b) is built in PR #53 (`1729a1f`), with its tests
in `tests/test_set_checked.py` and its fixture,
`tests/fixtures/checkbox_rules_page.html`, added in `1b5f702`. The action is
`a3f78b9`, its tests `0ad3668`, and a docstring fix `8fdc548`. B1 to B4 and B6
are covered. B4 asserts part of a reason string that two paths share (section
9), and no case is written to reach the end-state guard. **Read from the code
(2026-12-16)**

Slice (b), checkbox rules. **Owner decision (2026-12-06)**
- B1. Fixture: new, written in this slice, a box that starts unchecked with a
  click counter. Setup: none. Call: `set_checked` with true. Expected: `done`,
  and the end state is checked. Rests on the measured paragraph in section 7.
- B2. Fixture: new, written in this slice, a box that starts checked with a
  click counter. Setup: none. Call: `set_checked` with true. Expected: `done`,
  with a reason saying the box was already set and nothing was clicked. Rests on
  the measured paragraph in section 7.
- B3. Fixture: new, written in this slice, a box that starts unchecked. Setup:
  none. Call: `set_checked` with false. Expected: `done`, with the same
  already-set reason. Rests on the measured paragraph in section 7.
- B4. Fixture: new, written in this slice, a box whose click handler prevents
  the change. Setup: none. Call: `set_checked` with true. Expected: `error`,
  with the reason `_NOT_TAKEN_REASON`, "the change was attempted and did not
  take" (section 9). The test asserts status error, that `already set` is
  absent from the reason and `attempted` is present, that the counter reads
  `1` and that the end state reads `unchecked`. It does not assert the full
  reason, so it cannot tell which of the two paths in section 9 wrote it.
  Which path B4 takes in a test run, and whether any test reaches the
  end-state guard, is **Unknown (2026-12-16)**. Rests on the measured
  paragraph in section 7 and the mapping in section 9.
- B6. Fixture: new, written in this slice, any checkbox. Setup: none. Call:
  `set_checked` with no boolean. Expected: `error` with a reason, from input
  validation before the fresh read. No Measured paragraph; rests on sections 2
  and 6, Owner decision (2026-12-06).

Slice (c), fill. **Owner decision (2026-12-06)**
- C1. Fixture `basic_page.html`. Setup: a text input that holds a value. Call:
  `fill` with new text. Expected: `done`, and the value reads the new text.
  Rests on the measured paragraph in section 8.
- C2. Fixture `basic_page.html`. Setup: the same input. Call: `fill` with an
  empty string. Expected: `done`, and the value reads empty. Rests on the
  measured paragraph in section 8.
- C3. Fixture: new, written in this slice, a read-only text input. Setup:
  `readonly` on the input, and not `disabled`. Call: `fill`. Expected:
  `not_actionable`, with the value unchanged and no timeout, because a read-only
  input is to be reported as not allowed (section 8). Rests on the measured
  paragraph in section 8, which records the timeout of a raw call rather than of
  the executor. The read-only branch this case waited on has landed, and the
  case cannot pass yet because `fill` is not built. **Read from the code
  (2026-12-08)**
- C4. Fixture `disabled_submit_page.html`, the text input labelled `Email`.
  Setup: the input is disabled. Call: `fill`. Expected: `not_actionable`,
  because a disabled control returns `not_actionable` for every kind (section 6)
  and `fill` needs `text_input_allowed` true (section 8), both Owner decision
  (2026-12-06); no Measured paragraph covers that executor outcome, since the
  section 5 `TimeoutError` was measured on a raw call that bypasses the
  read-field check.
- C5. Fixture `basic_page.html`. Setup: a text input. Call: `fill` with the text
  missing. Expected: `error` with a reason, decided by input validation before
  the fresh read, per section 6's order of checks and section 8. No Measured
  paragraph; rests on sections 6 and 8, Owner decision (2026-12-06).
- C6. Fixture `basic_page.html`. Setup: a text input. Call: `click` with a text
  supplied. Expected: `error` with a reason, from input validation before the
  fresh read. No Measured paragraph; rests on sections 6 and 8, Owner decision
  (2026-12-06).
- C7. Fixture `basic_page.html`. Setup: a text input. Call: `fill` with a
  boolean supplied. Expected: `error` with a reason, from input validation
  before the fresh read. No Measured paragraph; rests on sections 6 and 8,
  Owner decision (2026-12-06).
- C8. Fixture `basic_page.html`. Setup: a text input and a link. Call: `fill`
  with a text, then `click` on the link with that same text supplied.
  Expected: `done` and then `error`, and in neither reason does the supplied
  text appear. No Measured paragraph; rests on sections 6 and 8, Owner decision
  (2026-12-06).

Status (2026-12-18): slice (c) is built. `fill` and its private helper
`_fill_handle` are in `src/typed_browse/actions.py` (`caa7698`), and the
tests are in `tests/test_fill.py` (`09ae545`). **Read from the code
(2026-12-18)**

What the tests assert. C1 fills the `City` field of `basic_page.html` with
"Porto" and asserts status `done`, that the field reads "Porto", and that
"Porto" is not in the reason. C2 fills the same field with an empty string
and asserts status `done` and that the field reads empty. C5 calls `fill`
with the text omitted, so the default `None`, and asserts status `error` and
that the field still reads "Lisbon". C5 asserts neither the reason text nor
a call count. The value assertions read the page from the test side; `fill`
does not read the value back, per section 8. C1 is the only test that
asserts the reason lacks the text, and it does so on the `done` path. For
C8, the fill half is asserted only as far as C1 goes; no test asserts an
`error` reason lacks the text, no test runs C8's two calls in sequence, and
no test covers the click half, C3, C4, C6 or C7. **Read from the code
(2026-12-18)**

Pointer (2026-12-18): the statement above that no test covers C7 is
superseded by the correction beneath the C7 paragraph below. That is the
only change to what this paragraph says.

C3 and C4 are moved to slice (e) by **Owner decision (2026-12-18)**, like
B5, because both need the `not_actionable` checks that slice (e) adds and
slice (c) does not carry. C6 and the click half of C8 are moved to the
slice that builds `act` by **Owner decision (2026-12-18)**, because `click`
takes no text parameter.

C7 is not moved and not built; its slice is pending an owner decision.
**Unknown (2026-12-18)** As of 2026-12-18, a direct `fill` call with a
boolean returns `error`, because `isinstance(True, str)` is false, but no
test covers it. **Read from the code (2026-12-18)**

Correction (2026-12-18): C7 is built as the test
`test_c7_bool_text_is_an_error` in `tests/test_fill.py`, in slice (c); the
**Owner decision (2026-12-18)** in `docs/decisions.md`, 2026-12-18 entry,
item 2, settled it. The test is commit `d5e2148` "Add fill boolean test" on
local branch `fill-code`, over `caa7698`; nothing is pushed, and it is not on
`fill-action` or `main`. It passes on arrival: 104 passed and
`ruff check . --no-cache` clean, with `actions.py` unchanged, so passing on
arrival is now **Verified (2026-12-18)**. It asserts status `error` and that
the `City` field still reads "Lisbon", mirroring C5. It asserts no reason
text and no call count, so the "error with a reason" wording for C7 above is
asserted only as far as the status. **Verified (2026-12-18)**

Pointer (2026-12-18): PR #55 is merged to `main` as `2c53eb2`. The three
statements in the Correction above about the branch location of C7 (that it was
commit `d5e2148` on local branch `fill-code` over `caa7698`, that nothing was
pushed, and that it was not on `main`) are superseded. C7 is now on `main`.

As of 2026-12-18, the C3 fixture wording is corrected:
`readonly_input_page.html` is already committed under `tests/fixtures/`, so
C3 needs no new fixture. The fixtures list above holds the count and the
directory is the list; this paragraph does not enumerate it. **Read from the
code (2026-12-18)**

No probe or test measured `fill` on a detached node, `fill` on a non-text
control, or the executor's outcome on a read-only input. **Unknown**

Slice (d), stale page. **Owner decision (2026-12-06)**
- D1. Fixture `basic_page.html`. Setup: a fingerprint that differs from the live
  page. Call: any action. Expected: `stale`, with nothing acted on. No Measured
  paragraph; rests on section 5, Owner decision (2026-12-05).
- D2. Fixture `basic_page.html`. Setup: the page after a fill on the text input,
  with the fingerprint taken before it. Call: `fill` again. Expected: `done` and
  not `stale`, because the fingerprint covers no values, so the stale check
  cannot see the first fill. Rests on the measured paragraph in section 7 and
  the code fact in section 5.
- D3. Fixture `basic_page.html`. Setup: the page after a check on the box
  labelled `Subscribe`, with the fingerprint taken before it. Call:
  `set_checked` with true. Expected: `done` and not `stale`, because the
  fingerprint covers no checked state, so the stale check cannot see the earlier
  check. Rests on the measured paragraph in section 7 and the code fact in
  section 5.
- D4. Fixture `basic_page.html`. Setup: a fingerprint that differs from the live
  page, together with an index beyond the last control of the fresh read. Call:
  any action. Expected: `stale`, not `bad_index`, because the stale check runs
  before the index check. No Measured paragraph; rests on section 6, Owner
  decision (2026-12-06).

Slice (e), not actionable and blocked. **Owner decision (2026-12-06)**
- E1. Fixture `disabled_submit_page.html`. Setup: a disabled button. Call:
  `click`. Expected: `not_actionable`, because a disabled control returns it for
  every kind. No Measured paragraph; rests on section 6, Owner decision
  (2026-12-06).
- E2. Fixture `basic_page.html`. Setup: a link. Call: `fill`. Expected:
  `not_actionable`, because a link is not a text input. No Measured paragraph;
  rests on section 6, Owner decision (2026-12-06).
- E3. Fixture `basic_page.html`. Setup: an index beyond the last control of the
  fresh read. Call: any action. Expected: `bad_index`. No Measured paragraph;
  rests on section 3, Owner decision (2026-12-06).

- B5. Fixture `basic_page.html`. Setup: none. Call: `click` on a checkbox.
  Expected: `not_actionable`, so that `set_checked` is the only way to change a
  box. No Measured paragraph; rests on section 6, Owner decision (2026-12-05),
  quoted from that section. Moved here from slice (b) by **Owner decision
  (2026-12-14)**, because the case needs the type check that slice (e) adds and
  slice (b) does not carry.

- C3 and C4, from slice (c). Moved here from slice (c) by **Owner decision
  (2026-12-18)**, like B5, because both need the `not_actionable` checks
  that slice (e) adds and slice (c) does not carry. C3 uses the committed
  `readonly_input_page.html`; C4 uses `disabled_submit_page.html`. **Read
  from the code (2026-12-18)**

No executor case expects `blocked`: section 3 decides that the policy wrapper
is its only producer. **Owner decision (2026-12-06)**

Every case here is offline, uses a local fixture, and names no timeout value, no
elapsed time and no fingerprint hash. **Proposed (needs owner decision)**

## 12. Deferred items

Each item records a decided part and a part that is Unknown. **Unknown**

- The policy wrapper and its position outside the executor. Decided: `policy/`
  is pure deterministic code with no network and no model calls, per CLAUDE.md,
  and policy stays outside the executor in `policy/`, per the 2026-12-05 entry
  of `docs/decisions.md`. The executor never returns `blocked`, and the policy
  wrapper is its only producer. **Owner decision (2026-12-05)**, quoted from
  section 3. Unknown: how the wrapper is called, what it returns, and how its
  refusals are recorded.
- The hard label blocklist. Decided: it covers payment and checkout style
  controls, is enforced in code before `act`, and CLAUDE.md records its full
  contents as UNKNOWN. Unknown: the list itself.
- The URL allowlist. Decided: `http(s)` only, with `file:`, localhost and
  private or metadata addresses blocked in hosted mode, and CLAUDE.md records
  the allowlist contents as UNKNOWN. Unknown: those contents, and how a
  non-`http(s)` URL is refused.
- Cost and rate controls. Decided: per-run caps on steps, Jev calls and Groq
  calls plus a request-rate limit, with CLAUDE.md recording the cap values as
  UNKNOWN and requiring them to be configuration. Unknown: every cap value, the
  rate limit, and every price figure.
- Trace events and redaction. Decided: each of the four operations emits a
  trace event, and state transitions and each step are persisted, with no
  secrets stored and cookies and credentials redacted. Emails and phone numbers
  are redacted in exports, and page HTML is not logged at info level, per
  CLAUDE.md. Unknown: the event names, their fields, and where redaction
  happens.

No executor case expects `blocked`, per section 3, so no case covers the
wrapper's own behaviour, the blocklist, the allowlist, the caps, trace events or
redaction. **Unknown**
