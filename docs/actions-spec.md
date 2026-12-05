# Browser Actions Specification: First Slices

This document specifies browser actions for TypedBrowse. It is separate from
`docs/snapshot-spec-milestone1.md`, which stays the source of record for the
snapshot. Sections are added one at a time, so this file is unfinished.

**Labels used throughout:** every statement below is marked **Owner decision
(2026-12-05)**, **Proposed (needs owner decision)**, **Read from the code
(2026-12-05)** or **Unknown**. **Read from the code (2026-12-05)** marks a
fact about the repository as read from its files on that date; it is not a
decision and not a proposal.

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
that change. How `set_checked` handles it is not decided here. **Proposed
(needs owner decision)**

For the window after the read: if the live node is detached when the action
runs, return `stale`; any other failure or timeout from the browser returns
`error`; no retry in either case. After a timeout it is Unknown whether the
action took effect, and the result must not claim it did not. **Proposed
(needs owner decision)**

Unknown: how Playwright's click checks and timeouts behave on our fixtures.
This is unmeasured. A probe is to be scheduled before slice (a), and no
timeout value is proposed here. **Unknown**

## Sections still to write

- Section 6: the policy wrapper and the blocklist.
- Section 7: the URL allowlist.
- Section 8: `set_checked` rules and when not to toggle, and whether reading
  the live checked state at action time makes the fingerprint gap, which does
  not cover checked state, harmless for checkboxes.
- Section 9: `fill` and the 2,000-character cap.
- Section 10: error mapping and trace events.
- Section 11: fixtures and test cases for the action slices.
- Section 12: cost and rate controls for actions.
