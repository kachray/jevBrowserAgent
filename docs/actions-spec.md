# Browser Actions Specification: First Slices

This document specifies browser actions for TypedBrowse. It is separate from
`docs/snapshot-spec-milestone1.md`, which stays the source of record for the
snapshot. Sections are added one at a time, so this file is unfinished.

**Labels used throughout:** every statement below is marked **Owner decision
(2026-12-05)**, **Proposed (needs owner decision)**, **Read from the code
(2026-12-05)**, **Measured (date given where used)** or **Unknown**. **Read
from the code (2026-12-05)** marks a fact about the repository as read from its
files on that date; it is not a decision and not a proposal. **Measured (date
given where used)** marks a behaviour observed by running a probe on local
fixtures, with the owner's terminal output as the evidence; it holds only for
the Playwright and Chromium versions recorded with it.

## 1. Scope

Browser actions are not built. Nothing in this document is implemented.
**Owner decision (2026-12-05)**

The only code under `src/typed_browse/` today is the snapshot model, the
fingerprint, the text normalizer and `observe()`, and every other module under
it is an empty package file. **Read from the code (2026-12-05)**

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

The executor takes only a fingerprint, an index, an action kind and optional
text. It never takes selectors, coordinates or scripts. **Owner decision
(2026-12-05)**

The action kinds are `click`, `set_checked` and `fill`. `set_checked` carries
one boolean, the wanted state. `fill` carries the text. This adds a boolean
beyond the owner's wording "optional text", so it is marked Proposed.
**Proposed (needs owner decision)**

`act` is a plain function, never a method that retries. Its inputs are the
four above plus that boolean. **Proposed (needs owner decision)**

## 3. ActionResult

`ActionResult` is a typed result with the statuses `done`, `stale`,
`not_actionable`, `bad_index`, `blocked` and `error`, in
`src/typed_browse/actions.py`. That module does not exist yet. **Read from the
code (2026-12-05)** `act` is never retried. **Owner decision (2026-12-05)**

Ruling: the policy layer wraps `act` and is the only producer of `blocked`.
The executor never returns `blocked`. The status exists in the type so the
wrapper can use it, and the executor test cases never expect it. **Owner
decision (2026-12-05)**

Per status, what it means and which layer produces it. **Proposed (needs
owner decision)**
- `done`: the action ran and the browser reported no failure. Executor.
- `stale`: the fresh fingerprint differs from the one passed in, or the live
  node was detached after the read (section 5). Executor.
- `bad_index`: the index is outside 0 to `control_count` minus 1 of the
  fresh read. Executor.
- `not_actionable`: the control exists but is disabled, or the action is not
  allowed for its control type. Executor.
- `blocked`: refused by policy before the action ran. Policy wrapper only.
- `error`: an unexpected failure. Executor.

The result fields are not final. One proposal: the status plus a short reason
string, and nothing else. **Proposed (needs owner decision)**

## 4. The shared read

An index resolves to a live node by re-running the shared selection and
hidden filter and taking the Nth kept element. This needs a small refactor to
share the selection code. **Owner decision (2026-12-05)**

The re-run is the fresh read taken when `act` is called, and that one read
supplies both the fingerprint for the section 5 comparison and the live nodes,
so there is no second read. This is an interpretation of the two owner
decisions above, not a new decision. **Proposed (needs owner decision)**

What the code does today, read from `src/typed_browse/browser/observe.py`: the
page-side script runs one `page.evaluate` call and selects `a[href]`,
`button`, `input:not([type])`, `input[type="text" i]`,
`input[type="search" i]`, `input[type="checkbox" i]` and
`input[type="submit" i]`, so links, buttons, text inputs, checkboxes and
submit inputs only. The hidden filter and the index assignment happen in
Python after that call, in the same loop: an element is dropped when
`element["display"] == "none" or element["visibility"] == "hidden"`, and the
index is `len(controls)` at the moment of the append. No function returns the
kept elements or the element at index N today. **Read from the code
(2026-12-05)**

The refactor introduces one shared read, named `read_controls`, in the browser
package. It does one page-side pass and returns the Snapshot together with a
way to reach each kept control's live node. `observe()` becomes a thin caller
that returns only the Snapshot, with no change in behaviour. The existing 87
tests are the safety net for that refactor, which must be its own slice, on
its own branch, before any action code. **Proposed (needs owner decision)**

The stale check and the resolution use one read, not two. Two reads leave a
window where the page can change between them; a single read removes that
window but not the window between the read and the action. **Owner decision
(2026-12-05)**

Unknown, recorded: whether the hidden filter covers a control inside a hidden
ancestor. The filter reads only each element's own `display` and
`visibility`, so such a control is indexed today, and whether Playwright then
refuses to act on it is unmeasured. **Unknown**

Unknown, recorded: whether `element.labels` resolves a label outside a form.
**Unknown**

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
that change. How `set_checked` handles it is not decided here. Section 7
proposes how. **Proposed (needs owner decision)**

For the window after the read: if the live node is detached when the action
runs, return `stale`; any other failure or timeout from the browser returns
`error`; no retry in either case. After a timeout it is Unknown whether the
action took effect, and the result must not claim it did not. **Proposed
(needs owner decision)**

Unknown: how Playwright's click checks and timeouts behave on our fixtures.
This is unmeasured. A probe is to be scheduled before slice (a), and no
timeout value is proposed here. **Unknown**

## 6. Click, and which action fits which control

`click` is allowed on a link and a button. **Owner decision (2026-12-05)**

`click` on a checkbox returns `not_actionable`, so `set_checked` is the only way
to change a checkbox. **Owner decision (2026-12-05)**

The stale check runs before the action, and policy lives outside the executor.
**Owner decision (2026-12-05)**

Action kind against control type. **Proposed (needs owner decision)**

| Action kind | Allowed control types |
|---|---|
| `click` | `link`, `button` |
| `set_checked` | `checkbox` |
| `fill` | `text_input` |

Any other pairing returns `not_actionable` with a reason, and a disabled control
returns `not_actionable` for every kind. **Proposed (needs owner decision)**

Which fresh-read fields decide that, from `src/typed_browse/browser/observe.py`:
`disabled` is the element's own `disabled` property compared with `true`;
`actionable` is `not disabled`; `text_input_allowed` is
`control_type == "text_input" and not disabled`; `current_value` is the value
for a text input, the string "checked" or "unchecked" for a checkbox, and null
otherwise. **Read from the code (2026-12-05)**

The table above is decided by `control_type` together with those fields, taken
from the fresh read, not from a Playwright timeout and not from a failed
interaction. **Proposed (needs owner decision)**

Input validation comes first, before the fresh read, because it needs no
browser: an input combination that the action kind does not take returns `error`
(section 8). Then take the fresh read; if the read itself fails, the result is
`error`, and section 9 will map the failures. Then the stale check, then
`bad_index`, then `not_actionable`, then the action. Taking input validation
before the fresh read is an interpretation of the owner decision that the stale
check comes first (section 5): validation does not touch the page, so it cannot
act on a stale one. **Proposed (needs owner decision)**

Stale comes before `bad_index` because a stale index can point at a control the
caller did not mean, so the index is not meaningful until the fingerprint
matches. **Proposed (needs owner decision)**

`done` after a click means the click was dispatched without a browser failure.
It does not mean the page changed, and it does not mean the goal was met; the
next read and the independent verifier judge effects. **Proposed (needs owner
decision)**

A submit input is indexed as `button`, because `_control_type` in
`src/typed_browse/browser/observe.py` maps a lowercased type attribute of
"submit" to `button`, so the table above permits clicking it. **Read from the
code (2026-12-05)**

Unknown, recorded: what a click on a link with a fragment `href` does to the URL
and the nodes, and what a click on a submit input does, on our fixtures. Both
are unmeasured and belong to the probe. **Unknown**

## 7. set_checked

`set_checked` reads the live checked state of the resolved node. If it already
equals the wanted state, nothing is clicked and the result is `done` with a
reason that says the box was already set. If it differs, exactly one change is
made, and the end state must equal the wanted state or the result is `error`.
If the end state still differs after a change was made, the reason must say a
change was attempted and must not claim nothing happened (section 5). **Proposed
(needs owner decision)**

How the change is made is Unknown until the probe: Playwright's own
checked-state methods and a read-then-click are both possible, and this spec
does not choose. **Unknown**

Section 5 left open how `set_checked` handles the fingerprint gap on checked
state. It resolves for a checkbox's end state, because `set_checked` is
idempotent in the wanted state: the box is read, changed only if it differs, and
confirmed to equal the wanted state. A stale check cannot see another actor's
change to checked state, but the executor's own read and end-state check cover
the outcome it reports. This needs the owner's decision. **Proposed (needs owner
decision)**

What Jev can see of checked state, from `src/typed_browse/browser/observe.py`:
`current_value` for a checkbox is the string "checked" or "unchecked", derived
from the node's `checked` property, so the snapshot carries the live checked
state at observation time. **Read from the code (2026-12-05)**

Unknown, recorded: how the wanted boolean for `set_checked` is chosen. It
depends on the Jev contract, which is Unknown; this spec only takes the boolean
as an input. **Unknown**

CLAUDE.md ends a run after repeated inert actions, which it describes as
non-wait actions with no page change. **Read from the code (2026-12-05)**

Unknown, recorded: how a loop would measure page change is not defined in any
file read for this spec, so a loop that reads an unchanged fingerprint as no
page change would count `set_checked` and `fill` as inert. This is an open item
for the loop design; this spec does not solve it. **Unknown**

## 8. fill

`fill` replaces the text of the field. **Owner decision (2026-12-05)**

The 2,000-character cap stays in `field_text`, in `llm/`, outside the executor.
**Owner decision (2026-12-05)**

The executor enforces no length cap, so no executor test case covers the cap.
**Proposed (needs owner decision)**

`fill` is allowed only when `control_type` is `text_input` and
`text_input_allowed` is true; otherwise the result is `not_actionable`.
**Proposed (needs owner decision)**

`fill` with the text missing returns `error` with a reason. A text supplied with
`click` or `set_checked`, and a boolean supplied with `click` or `fill`, also
return `error` with a reason. `error` is used here only because the owner fixed
six statuses; a different treatment would be a new decision. **Proposed (needs
owner decision)**

An empty string is a valid text and clears the field. **Proposed (needs owner
decision)**

`act` does not read the value back after filling. This differs from
`set_checked`, which confirms its end state (section 7); the difference is
deliberate and needs the owner's decision. **Proposed (needs owner decision)**

The result's reason string never contains the filled text. **Proposed (needs
owner decision)**

`text_input_allowed` does not consider the `readonly` attribute:
`src/typed_browse/browser/observe.py` reads only the `disabled` property, so a
read-only text input is reported as allowed. **Read from the code (2026-12-05)**

Unknown, recorded: what `fill` does on a read-only text input on our fixtures.
It is unmeasured and belongs to the probe. **Unknown**

## 10. Playwright probe plan

The probe measures the Unknown statements in sections 4 to 8 that a browser can
settle, so that sections 9 and 11 are written from measured behaviour. It
decides nothing by itself. **Proposed (needs owner decision)**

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
  records the exception class name, the first line of its message, and the
  elapsed milliseconds, and never retries.
- The probe uses short explicit timeouts. Those timeouts are probe settings,
  not proposals, and must not be copied into the spec as values.
- The run records the date, the Python version, the installed Playwright
  package version and the Chromium version reported by the browser.

The cases. Each case gives its ID, the question, what is recorded, and which
Unknown or proposal it informs. **Proposed (needs owner decision)**
- P1. Hidden ancestor, observation. Whether a control inside an ancestor with
  `display: none` is listed by `observe()`. Record the control count and the
  labels. Informs the section 4 Unknown on hidden ancestors.
- P2. Hidden ancestor, action. Click a handle to that control with a short
  timeout. Record whether it succeeded, or the exception. Informs the same
  Unknown and the check order in section 6.
- P3. Label across a form boundary. A text input in a form, labelled by a
  `for` attribute label outside that form; and one wrapped by its own label
  inside the form. Record `accessible_label` from `observe()` and whether
  `element.labels` is non-empty. Informs the section 4 Unknown on labels.
- P4. Fragment link. Click the link with a fragment `href` on `basic_page`.
  Record the URL before and after, the fingerprint before and after, and
  whether the earlier handles are still connected. Informs the section 6
  Unknown.
- P5. Submit input. Click a submit input in a small form with a local target.
  Record the URL before and after, the fingerprint before and after, and
  whether the earlier handles are still connected. Informs the section 6
  Unknown.
- P6. Disabled control. Click a disabled button and fill a disabled text input,
  each with a short timeout. Record the exception and the elapsed time.
  Informs the section 6 proposal that disabled is decided from the read, not
  from a timeout.
- P7. Covered control. Click a button covered by an overlay that intercepts
  pointer events, with a short timeout. Record the exception, the elapsed time
  and the fingerprint after the timeout, the last so that the case also shows
  whether a timed-out click took effect. Informs section 5 on click checks and
  on whether a timed-out action took effect, and section 9.
- P8. Detached node. Hold a handle, remove its element from the page, then
  click the handle; separately, reload the page and click an old handle.
  Record the exception class and the first message line for each. Informs the
  section 5 proposal that a detached node returns `stale`, and section 9.
- P9. Checked-state mechanics. For a checkbox: unchecked to checked, already
  checked asked to be checked (record whether a click event fired, using a
  counter in the page), and checked to unchecked; and for a checkbox whose
  click handler prevents the change, record what happens. Try the Playwright
  checked-state methods on a handle and record any `AttributeError` instead of
  assuming a method exists. Informs the section 7 Unknown on how the change is
  made and the end-state error rule.
- P10. Fill semantics. On a text input that already has a value, fill with new
  text, then fill with an empty string; record the value read back each time.
  Informs the section 8 proposals that `fill` replaces the text and that an
  empty string clears the field.
- P11. Read-only input. Fill a read-only text input with a short timeout.
  Record the exception, the elapsed time and the value afterwards. Informs the
  section 8 Unknown.
- P12. Fingerprint inertness. Record the `observe()` fingerprint before and
  after a fill, after a check, and after the fragment-link click of P4.
  Informs the section 7 Unknown on page change as seen by a loop.

Not covered. **Proposed (needs owner decision)**
Real websites, timing under load, other browsers, concurrent pages, and the Jev
contract. The wanted boolean for `set_checked` cannot be probed and stays
Unknown.

After the run, each case that was run is recorded in the section it informs,
with the Measured label and the date, and the matching Unknown statement is
removed or narrowed in the same edit. **Proposed (needs owner decision)**

## Sections still to write

- Section 9: error mapping, which Playwright failures map to `error` and which
  to `stale`; written after the probe results (section 10).
- Section 11: fixtures and numbered test cases, grouped by slices (a) to (e);
  written after the probe results.
- Section 12: deferred items, each marked Unknown: the policy wrapper and the
  blocklist, the URL allowlist, cost and rate controls, and trace events with
  redaction.
