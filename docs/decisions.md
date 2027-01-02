# Decisions

## 2026-10-12
- T01: dependency set chosen unilaterally by Claude Code, without prior owner approval -
  runtime: playwright, fastapi, pydantic, httpx;
  dev: pytest, ruff, uvicorn. Versions left unpinned in pyproject.toml; uv.lock records
  resolved versions at first sync. Build backend: hatchling (required for src layout).
- Deferred (owner decisions pending): move typedbrowse-development-context.md to
  docs/development-context.md; NOTICE license choice (D11); CLAUDE.md stale status line
  ("no repository is verified to exist" - repo now exists).
- Retroactive review: owner inspected pyproject.toml, README.md, NOTICE, .env.example,
  progress.md, and decisions.md directly on 2026-10-12 and approved keeping them, after
  flagging that T01 was executed without prior approval (see CLAUDE.md working-method
  rules on approval and on Verified/Inferred/Unknown reporting).

## 2026-10-31
- Snapshot Milestone 1, section 2 (control fields): three owner decisions, recorded here
  because docs/snapshot-spec.md (v0.1) still lists them as open and does not contain them.
  1. `visible` field: kept. Always true in Milestone 1, because hidden elements are excluded
     from controls entirely (parent section 6).
  2. `role` field: the element's explicit `role` attribute if present, otherwise null.
  3. `current_value` for a checkbox: the string "checked" or "unchecked".
- Source of record: docs/snapshot-spec-milestone1.md, section 2, committed in 4371b18.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been updated
  to match; the two documents differ until the parent spec is revised.

## 2026-11-03
- Snapshot Milestone 1, sections 5 and 6: owner decisions, recorded here because
  docs/snapshot-spec.md (v0.1) leaves them open and does not contain them.
  Section 5 (visibility and text rules):
  1. An element that is off-screen but reachable by scrolling counts as visible and is indexed.
  2. `accessible_label` for buttons and links is the element's own rendered text, the same value
     as `visible_text`. Known gap: an icon-only control that has only an `aria-label` gets a
     null label.
  Section 6 (fingerprint):
  3. `disabled` contributes to the fingerprint.
  4. The hashed text is a compact JSON array of the page URL and, for each control in index order,
     its `control_type`, `accessible_label` and `disabled`, in the form
     `[url, [[control_type, accessible_label, disabled], ...]]`, with no extra whitespace and
     encoded as UTF-8. A null `accessible_label` stays null and is not converted to an empty
     string. The control count is not hashed separately, because the array length already
     carries it.
  5. The fingerprint keeps the "sha256:" prefix, followed by the hex digest.
  6. `current_value` does not contribute to the fingerprint (the parent proposes this but lists it
     as unsettled).
- Source of record: docs/snapshot-spec-milestone1.md, section 5 committed in 008467e and
  section 6 committed in c680bd8.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been updated
  to match; the two documents differ until the parent spec is revised.

## 2026-11-07
- Snapshot Milestone 1, section 7 (security and privacy): two owner decisions,
  recorded here because docs/snapshot-spec.md (v0.1) does not contain them.
  1. `current_value` is populated only for checkbox controls (the string "checked"
     or "unchecked") and for `text_input` controls whose `input_type` is "text" or
     "search". It is null for every other control type and input type. This narrows
     and extends the 2026-10-31 decision on `current_value` for checkboxes.
  2. File inputs are excluded from `controls` entirely, like password and hidden
     inputs.
- Related: section 2's `current_value` row label was changed to "Owner decision
  (not in v0.1)" to match, committed in ea74739.
- Source of record: docs/snapshot-spec-milestone1.md, section 7 committed in
  f03e185.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-10
- Snapshot Milestone 1, sections 2, 3 and 8: owner decisions, recorded here because
  docs/snapshot-spec.md (v0.1) does not contain them.
  1. HTML elements map to control types as follows: `<a>` with an `href` is `link`;
     `<button>` and `<input type="submit">` are `button`; `<input>` with type `text`,
     `search` or no type is `text_input`; `<input type="checkbox">` is `checkbox`; any
     other element indexed as a control is `unknown`. Which other elements are indexed
     as `unknown` is still open.
  2. A disabled control has `actionable: false`. A disabled `text_input` also has
     `text_input_allowed: false`.
  3. Test fixtures live in `tests/fixtures/` and are named `basic_page.html`,
     `hidden_input_case.html` and `disabled_submit_page.html`. They contain ASCII text
     only, because how non-ASCII text is hashed is still open.
- Source of record: docs/snapshot-spec-milestone1.md, sections 2 and 3 committed in
  85b19ac and section 8 committed in 24b8d18.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-18
- Snapshot spec section 6 (fingerprint) and section 8.4 (golden vectors): one owner
  decision, recorded here because docs/snapshot-spec.md (v0.1) does not contain it.
  1. The hashed text is written with raw UTF-8 characters, not with unicode escape
     sequences, so non-ASCII characters are hashed as their UTF-8 encoding.
- Related: golden vector G3 was added as a row in section 8.4 and as a test, and the
  open item about non-ASCII hashing was removed from the spec.
- Related: the 2026-11-10 entry said the fixtures contain ASCII text only because this
  question was still open; this entry closes it.
- Source of record: docs/snapshot-spec-milestone1.md committed in 2c02988; test
  committed in ed01433.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-20
- Snapshot spec section 3 (control types): one owner decision, recorded here
  because docs/snapshot-spec.md (v0.1) does not contain it.
  1. In Milestone 1 only the elements in the section 3 mapping are indexed as
     controls. Any other element, or any other input type, is not indexed. The
     type `unknown` stays defined in the schema but is never produced in
     Milestone 1. Examples of what is not indexed: an `a` element without an
     `href`, `textarea`, `select`, radio inputs, and input types other than
     `text`, `search`, `checkbox` and `submit`. Password, hidden and file inputs
     stay excluded as already decided. Real handling of unsupported controls is
     left to a later revision, together with the `unsupported_control_case`
     fixture.
- Related: the 2026-11-10 entry, decision 1, said which other elements are indexed
  as `unknown` was still open. This entry settles it: the fallback rule "any other
  element indexed as a control is `unknown`" is replaced with the not-indexed rule,
  and the open item was removed from section 3 of the spec.
- Source of record: docs/snapshot-spec-milestone1.md section 3, committed in
  9951b5e.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-20 (continued)
- Snapshot spec section 2 (control fields) and section 8.4 (open items): one
  owner decision, recorded here because docs/snapshot-spec.md (v0.1) does not
  contain it.
  1. `link` (an `a` element with an `href`): actionable true, text_input_allowed
     false, visible_text the rendered text, input_type null, current_value null.
  2. `button` (the `button` element): the same five values as `link`.
  3. `text_input`: actionable true, text_input_allowed true, visible_text null,
     input_type the type attribute lowercased, or `text` if the attribute is
     absent, current_value the value, or the empty string if the value is empty.
  4. `checkbox`: actionable true, text_input_allowed false, visible_text null,
     input_type `checkbox`, current_value `checked` or `unchecked` as a string.
  `visible` is always true in Milestone 1, so actionable for a supported control
  depends only on disabled. The disabled rule from the 2026-11-10 entry stays.
- Related: an empty text input has current_value as the empty string, not null,
  so an empty value stays distinct from the null that means not applicable.
  This adds to the 2026-11-07 decision on current_value and does not change it.
- Related: section 5 rule 5 says visible_text is the control's own rendered
  text. The spec reconciles it with a null visible_text for text inputs and
  checkboxes by a note in section 2; rule 5 itself was left unchanged.
- Related: the `input` element with type `submit` is not decided. Its
  accessible_label, visible_text and input_type stay open in the section 8.4
  open block. Three open items were removed from that block: the empty text
  input current_value; visible_text and input_type for other controls; and
  actionable and text_input_allowed. No test asserts the new values yet.
- Source of record: docs/snapshot-spec-milestone1.md sections 2 and 8.4,
  committed in dfd2134.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-21
- Snapshot spec sections 1, 2, 5 and 8.4: two owner decisions, recorded here
  because docs/snapshot-spec.md (v0.1) does not contain them.
  1. The `input` element with type `submit` is a `button` by the 2026-11-10
     mapping. Its `accessible_label` is the `value` attribute,
     whitespace-normalized as in section 5 rule 7, and null if the attribute is
     absent; its `visible_text` is the same value; its `input_type` is `submit`;
     and `actionable`, `text_input_allowed` and `current_value` are as for the
     `button` element, so true, false and null when it is enabled, with the
     disabled rule staying. A submit input shows its `value` attribute as its
     button text, which is the own-rendered-text rule already decided for
     buttons. With no `value` attribute the browser shows a default label that
     is not read, so the label is null. Section 5 rule 8, the label element and
     then `placeholder`, does not apply to a submit input; that carve-out is
     stated in the spec, and rule 8 itself was not changed.
  2. Page-level values:
     a. `page.text_summary` is the page's rendered visible text,
        whitespace-normalized as in section 5 rule 7. It excludes content that
        is `display: none` or `visibility: hidden`, and excludes scripts and
        styles. It includes the text of buttons and links, with no
        deduplication against the controls. It excludes input values and
        placeholders, including the value of a submit input. It is the empty
        string if the page has no rendered text. There is no length cap in
        Milestone 1.
     b. `schema_version` is the string `typedbrowse.snapshot.v0.1-m1`, because
        the Milestone 1 fingerprint formula differs from the parent spec's, so
        the string says this is the Milestone 1 subset and not plain v0.1.
- Related: the 2026-11-20 (continued) entry said the submit input was not
  decided; this entry settles it, and the open item about the submit input was
  removed from the section 8.4 open block. What remains there is one sentence
  saying the section 2 values and the page-level values in sections 1 and 5 are
  decided but not yet asserted by any test.
- Related: the section 1 rows for `schema_version` and `page.text_summary` still
  read "Kept, Narrowed from v0.1"; the values are recorded as separate owner
  decisions below them. The section 5 adjusted note that `visible_text` and
  `accessible_label` still differ for inputs was left unchanged, and the new
  section 5 bullet states the submit exception beside it.
- Source of record: docs/snapshot-spec-milestone1.md sections 1, 2, 5 and 8.4,
  committed in f3083ac.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-22
- Snapshot spec section 8 (test cases): owner decisions, recorded here because
  docs/snapshot-spec.md (v0.1) does not contain them.
  1. A fourth fixture, `input_edge_cases`, with file
     `tests/fixtures/input_edge_cases.html`, is added to the fixture list. It
     has five controls: an empty text input, a text input with no type
     attribute, an input whose type is written in capital letters, an input of
     type `submit` with a value, and an input of type `submit` with no value.
     Its tests are I1 to I8 in the new section 8.5. The fixture file itself
     does not exist yet; it is a later step.
  2. New assertions pin the values decided on 2026-11-20 and 2026-11-21. B1 now
     checks that `schema_version` is the string
     `typedbrowse.snapshot.v0.1-m1`; B11 asserts `visible_text`, `input_type`,
     `actionable` and `text_input_allowed` for `basic_page`; H8 asserts what
     `page.text_summary` contains and excludes for `hidden_input_case`; D7
     asserts the same field values for `disabled_submit_page`. Existing test
     IDs B2 to B10, H1 to H7, D1 to D6 and G1 to G3 are unchanged.
  3. The `type` attribute of an input is matched without regard to case, both
     when the control type is chosen under the section 3 mapping and when
     `input_type` is lowercased under section 2, as HTML itself treats it. This
     is stated in the spec under the 8.5 table and labelled an owner decision.
- Related: the 2026-11-21 entry said the section 8.4 block held one sentence
  saying the values were decided but not yet asserted. That block was replaced
  by a list headed "Not yet asserted by any test", with two items:
  `page.text_summary` for a page with no rendered text, which is the empty
  string, and the exclusion of scripts and styles from `page.text_summary`. No
  fixture contains a script or style element.
- Related: the 2026-11-10 entry named three fixtures and said fixtures contain
  ASCII text only; the fourth fixture keeps the ASCII-only rule.
- Source of record: docs/snapshot-spec-milestone1.md section 8, committed in
  33668a8.
- Status: Proposed design, decided by the owner. docs/snapshot-spec.md has NOT been
  updated to match; the two documents differ until the parent spec is revised.

## 2026-11-27
- Snapshot data model: owner decisions, recorded here because
  docs/snapshot-spec-milestone1.md does not contain them.
  1. The model lives in src/typed_browse/snapshot.py at the package top level,
     not under browser/, so that jev/ and verify/ never need a browser/ import.
     It does not import src/typed_browse/browser/fingerprint.py, and that module
     does not import it either.
  2. Three pydantic models: Page, Control and Snapshot. All three use strict
     mode and forbid extra fields.
  3. The five nullable Control fields (accessible_label, visible_text, role,
     input_type, current_value) are required with no default. A missing key is
     rejected and an explicit null is accepted, so an empty string and a null
     stay distinct after a JSON round trip.
  4. observation_id is a string or null, default null. The Milestone 1 spec does
     not state its type, so the type follows the parent spec section 3.
  5. schema_version is a Literal of typedbrowse.snapshot.v0.1-m1 with that
     string as its default. Any other value is rejected.
  6. control_count is a stored integer. A value different from len(controls) is
     rejected.
  7. The model does not validate that indexes run 0 to n-1 in order. observe()
     assigns them, and tests H5 and I1 check them there. To be revisited when
     replay loads recorded snapshots.
  8. fingerprint is checked for format only: sha256: followed by 64 lowercase
     hex digits. The model never computes the hash; observe() will compute it
     with compute_fingerprint.
  9. The deferred fields (timestamp, text_truncated, control_count_truncated,
     stable_id, options, required) are rejected when passed, not silently
     ignored.
- Related: strict mode accepts nested plain dicts and lists of dicts in
  pydantic 2.14.1, checked read-only before the model was written.
- Related: the 28 tests in tests/test_snapshot.py cover these decisions; B7 is
  the JSON round trip.
- Related: docs/snapshot-spec-milestone1.md and docs/snapshot-spec.md are not
  changed by this entry.
- Source of record: src/typed_browse/snapshot.py and tests/test_snapshot.py,
  committed in dcc7390 and merged in PR #20. The test import order was fixed in
  aef64c0, merged in PR #21; that fix is not a decision.
- Status: Proposed design, decided by the owner.

## 2026-11-30
- Text normalizer and observe design: owner decisions, recorded here because
  docs/snapshot-spec-milestone1.md does not contain them.
  1. A non-breaking space (U+00A0) counts as whitespace for the section 5
     rule 7 normalization: it is collapsed and trimmed like any other
     whitespace.
  2. observe() is a plain synchronous function, observe(page) -> Snapshot.
     The page-side JavaScript only selects elements and reads raw strings
     and property values. Python applies every spec rule.
  3. The observe work is split into slices, one branch each, test-first:
     basic_page, hidden_input_case, disabled_submit_page, input_edge_cases,
     then the fingerprint through observe(). Each slice implements only what
     its fixture tests need.
  4. A link or button whose text is empty after normalization gets a null
     accessible_label, and so a null visible_text.
  5. An input with several labels takes the first non-empty normalized
     label. If none is non-empty, a text input falls back to its
     placeholder.
  6. A present-but-blank value attribute on a submit input gives a null
     label and a null visible_text. Not yet implemented: submit inputs are
     not selected until the input_edge_cases slice.
- Related: Python's whitespace set is wider than the five characters the
  tests cover (it also includes U+001C to U+001F, U+0085, U+2028 and U+2029;
  zero-width characters are not whitespace). The spec decides none of those,
  so no special handling exists and no test asserts them. Unpinned.
- Source of record: src/typed_browse/browser/text.py and tests/test_text.py,
  committed in cf1ad62 and 0fa90ce, merged in PR #28.
- Status: Proposed design, decided by the owner. This entry does not change
  docs/snapshot-spec-milestone1.md or docs/snapshot-spec.md.

## 2026-12-01
- observe() for basic_page: implementation decisions approved by the owner at
  plan review, recorded because the milestone spec does not contain them.
  1. The JavaScript is one module-level string constant in observe.py, an
     immediately invoked expression passed to page.evaluate. It reads only:
     no DOM mutation, no events, no network, no cookies or storage. It
     returns plain JSON-compatible data.
  2. The selector is built from the section 3 mapping, so password, hidden,
     file and every other unmapped input type is never selected and its
     value is never read: a[href], button, input:not([type]),
     input[type="text" i], input[type="search" i], input[type="checkbox" i].
     Submit inputs are not selected in this slice.
  3. page.text_summary is the normalized innerText of document.body.
  4. Labels come from the browser's own label association for the element,
     in tree order, using each label's innerText, then the normalizer. No
     ARIA computation.
  5. current_value for a text input is the DOM value property, not the
     attribute. For a checkbox it comes from the checked property.
  6. role is the raw attribute, passed through. An empty role attribute gets
     no special handling.
  7. observe() computes the fingerprint with compute_fingerprint over
     control_type, accessible_label and disabled, because the Snapshot model
     requires a valid fingerprint. No test asserts it through observe() yet.
  8. Temporary: disabled is always false and actionable is always true until
     the disabled_submit_page slice. visible is true permanently, per
     section 2.
- Related: the B6 test adds a non-empty assertion that the spec does not
  contain, so it cannot pass on an empty summary. The shared Playwright test
  fixtures (one headless Chromium per session, a fresh page per test, and a
  file URL helper) live in tests/conftest.py.
- Not handled in this slice: hidden-element filtering, submit inputs,
  disabled controls, duplicate labels, whitespace normalization of
  current_value.
- Source of record: src/typed_browse/browser/observe.py and
  tests/test_observe.py, committed in 5846036 and 9194cf5, merged in PR #29.
- Status: Proposed design, decided by the owner. This entry does not change
  docs/snapshot-spec-milestone1.md or docs/snapshot-spec.md.

## 2026-12-03
- observe() slices for hidden_input_case, disabled_submit_page and
  input_edge_cases: implementation decisions approved by the owner at plan
  review, recorded because the milestone spec does not contain them.
  1. Hidden elements (PR #32, f816009). The page-side JavaScript returns each
     element's computed display and computed visibility, read with
     getComputedStyle. Python drops an element whose display is none or whose
     visibility is hidden, before assigning an index, so indexes stay 0 to
     n-1 with no gap (section 5 rules 2 and 3, section 4 rules 2 and 5).
  2. Disabled controls (PR #33, 652dde1). The JavaScript returns the element's
     disabled property, compared with true so that elements without the
     property, such as links, give false and never undefined. Python sets
     disabled from it, actionable to not disabled, and text_input_allowed to
     true only for an enabled text input. This follows the section 2 owner
     decision. The temporary fixed values were removed.
  3. Submit inputs (PR #34, 083da18). The selector gains input[type="submit" i],
     and nothing else changed in it. A submit input is a button. Its
     accessible_label and visible_text are the normalized value property, null
     when the normalized value is empty or the attribute is absent, and its
     input_type is submit. A button element keeps input_type null, because the
     label and input_type changes apply only when the tag is input. The value
     property was checked read-only: it equals the attribute when present and
     is the empty string when absent.
  4. Test-first convention in these slices. Each slice added its tests in one
     commit (e119fcc, 202e025, 66ef5af), confirmed they failed for the
     predicted reasons, then added the implementation in a second commit
     (f816009, 652dde1, 083da18). The tests were appended to
     tests/test_observe.py, with the control_named helper and the INPUT_TABLE
     constant among the additions.
  5. D5 and D6 (disabled_submit_page) and I8 (input_edge_cases), together with
     B8 to B10, assert the fingerprint through observe(). They are
     deliberately not written yet and belong to a later fingerprint slice.
- Related: two test assertions are additions that the spec does not contain,
  each flagged in its docstring: H6 also asserts the sentinel strings are
  present in page.content(), and I7 also asserts text_summary is not empty.
  Both stop a test passing for the wrong reason. The earlier B6 addition is
  recorded in the 2026-12-01 entry.
- Not handled, unpinned, no fixture and no test asserts them:
  - an element inside an ancestor with display none still reports its own
    display as not none, so it is indexed;
  - the rendered-size part of section 5 rule 1 (zero-size elements);
  - a control inside a disabled fieldset, and aria-disabled, are not detected,
    because the disabled property only reflects the element's own attribute;
  - input types button, reset and image stay unindexed, per section 3;
  - a whitespace-only submit value gives a null label;
  - value is read as the DOM property, not the attribute;
  - before any real-website run, a fixture for the hidden-ancestor case is
    recommended.
- Source of record: src/typed_browse/browser/observe.py and
  tests/test_observe.py, committed in e119fcc and f816009 (PR #32), 202e025
  and 652dde1 (PR #33), 66ef5af and 083da18 (PR #34).
- Status: Proposed design, decided by the owner. This entry does not change
  docs/snapshot-spec-milestone1.md or docs/snapshot-spec.md.

## 2026-12-05
- Fingerprint slice (PR #36, merge 07b0812, tests commit c0181e1): B8, B9 and
  B10 for basic_page, D5 and D6 for disabled_submit_page, and I8 for
  input_edge_cases were added to tests/test_observe.py: the six tests the
  2026-12-03 entry recorded as deliberately unwritten. B8 and I8 check the
  sha256: prefix plus 64 lowercase hex digits and compare the fingerprint with
  an independently recomputed hash; B9 observes the unchanged page twice; B10
  changes the Save button text from test code and expects a different
  fingerprint; D5 enables Submit from test code and expects a different
  fingerprint with Submit's disabled false; D6 compares the disabled fixture's
  fingerprint with the recomputed hash. Owner-reported test count: 87 passed.
  That the six new tests account for the step from 81 to 87 is arithmetic, so
  Inferred.
- Independent-recompute design: expected_fingerprint(snapshot) in
  tests/test_observe.py rebuilds [page.url, [[control_type, accessible_label,
  disabled], ...]] in index order and hashes it with json.dumps,
  separators of comma and colon, ensure_ascii false and UTF-8, using only json
  and hashlib. It never imports or calls compute_fingerprint, so a bug shared
  with the implementation cannot pass silently. A null label stays None, which
  json writes as null.
- Mutation check, Inferred, from the Claude Code report only: two throwaway
  in-process runs patched the module attribute observe() looks up, one forcing
  disabled false for every control and one forcing accessible_label None for
  every control. No file was edited. The disabled mutation broke D5 and D6;
  the label mutation broke B8, B10, D6 and I8. B9 and D5 survived the label
  mutation. Nothing more was measured.
- Browser actions, owner decisions confirmed at plan review on 2026-12-05.
  Status: Proposed design, decided by the owner. Not yet in a spec.
  1. First slices: click on link, button and checkbox; fill on text_input. No
     select, scroll or wait yet.
  2. The executor takes only a fingerprint, an index, an action kind and
     optional text. Never selectors, coordinates or scripts.
  3. An index resolves to a live node by re-running the shared selection and
     hidden filter and taking the Nth kept element, which needs a small
     refactor to share the selection code.
  4. Stale check first: re-observe, compare fingerprints, return stale and do
     nothing on a mismatch.
  5. A typed ActionResult (done, stale, not_actionable, bad_index, blocked,
     error) lives in src/typed_browse/actions.py. act is never retried.
  6. set_checked(bool) is separate from click and never toggles a box that
     already matches.
  7. Fill replaces the text. The 2,000-character cap stays in field_text
     (llm/).
  8. Policy (blocklist, URL allowlist) stays outside the executor in policy/.
     That package already exists as an empty package, so this answer is the
     confirm-before-creating step CLAUDE.md asks for.
  9. Ruling: the policy layer wraps act and is the only producer of the blocked
     result; the executor never returns blocked.
  10. Ruling: click on a checkbox returns not_actionable, so set_checked is the
      only way to change a checkbox. Item 1's checkbox click is therefore
      served by set_checked.
- Ordering: docs catch-up first, then docs/actions-spec.md, then the actions
  slices.
- Source of record: tests/test_observe.py, committed in c0181e1 and merged in
  PR #36 (07b0812). The action decisions above are plan-review decisions with
  no commit yet.
- Status: Proposed design, decided by the owner. This entry does not change
  docs/snapshot-spec-milestone1.md or docs/snapshot-spec.md.

## 2026-12-06
- Browser actions, owner decisions taken on 2026-12-06. They are recorded in
  docs/actions-spec.md on main, every item labelled Owner decision
  (2026-12-06), committed in 7919403 on branch actions-spec-decisions and
  merged in PR #44 (merge commit 8b941a8). That spec is 710 lines, and none
  of it is implemented.
  1. Inputs: a fingerprint, an index, an action kind, optional text and an
     optional boolean. The boolean is new and supersedes the 2026-12-05
     wording "optional text" only. act is a plain function and never retries.
  2. ActionResult: error now covers an invalid input combination and any
     other failure, namely a timeout, a lost execution context, or a checkbox
     that did not change. The result is a status plus a short reason string
     for the first slices.
  3. One shared read supplies the stale check and the live nodes.
     Implementation order: the read_controls refactor first, then the
     observe() read-only change on its own branch, then slices (a) to (e).
  4. A detached node returns stale. Any other failure or timeout returns
     error, with no retry. After a timeout, whether the action took effect
     stays Unknown.
  5. The control-type pairing table is fixed. A disabled control returns
     not_actionable from the fresh read. Order of checks: validate the input,
     take the fresh read, run the stale check, then bad_index, then
     not_actionable, then act.
  6. done after a click means dispatched without a browser failure.
     set_checked is idempotent and confirms its end state.
  7. fill is allowed only on text_input with text_input_allowed true. Wrong
     argument combinations return error. An empty string is valid. fill has
     no read-back. The reason string never contains the filled text.
  8. observe() will report a read-only text input as not allowed, so fill
     returns not_actionable. This changes docs/snapshot-spec-milestone1.md
     later; that file is not edited by this entry. Not built.
  9. Error mapping: a timeout maps to error; the message "Element is not
     attached to the DOM" maps to stale; the message "did not change its
     state" maps to error; a lost execution context maps to error. Message
     matching has no pre-check, and cases A5, A6 and B4 pin the messages. The
     action timeout is a configuration value chosen in the first
     implementation plan.
  10. Case E4 is removed, because the executor never expects blocked. Cases
      B6, C6, C7, C8 and D4 are added; C3 and the pointer lines of C4, E1,
      E2 and E3 change.
- Still Proposed on purpose: the line that the executor enforces no length
  cap (section 8), and the failing-fresh-read sub-case in sections 6 and 9,
  where how observe() fails is Unknown. No value is set anywhere for the
  action timeout, the Jev contract, the Groq model or the policy lists.
- Source of record: docs/actions-spec.md, commit 7919403 on branch
  actions-spec-decisions, merged in PR #44 (8b941a8).
- Status: these are owner decisions, recorded in docs/actions-spec.md, and
  none of it is implemented.

## 2026-12-07
- Implementation tool, owner decision taken on 2026-12-07. Claude Code is
  configured in the owner's user-level settings file to use the third-party
  proxy https://tokenharbor.ai with the model deepseek-v4.1-flash:free. The
  implementer is therefore not a Claude model. The owner chose to keep this
  setup.
  1. Data path: prompts, code and pasted files pass through that proxy.
  2. Plugins: ponytail, caveman and context7 are enabled. None has been
     reviewed. What they change is Unknown. What the ponytail options ledger
     and sendNames do is Unknown.
  3. Token: a token for the proxy was exposed in a chat. The owner reports it
     was rotated on 2026-12-06. This was not checked from the repository.
  4. Language: closeouts came back in Chinese on several runs despite the
     English rule. The CLAUDE.md rule "Write every reply, closeout and
     summary in English" is untested on this model, and each Chinese
     closeout counts as a failure of that rule.
- Not changed: no repository file, setting or code changed because of this
  decision.
- Status: owner decision recorded; the setup and the plugins stay as they
  are.

## 2026-12-07 (continued)
- read_controls design, built in PR #47 (merge 3cccd6a). This carries out the
  2026-12-06 decision that the read_controls refactor comes first.
  1. read_controls(page) returns the Snapshot and the live handles together,
     with one querySelectorAll and one evaluate_handle and no second query.
  2. observe() stays as a thin caller that disposes the handles and returns
     only the Snapshot, so existing callers do not change.
  3. A test pins that handle N is the live node of control N.
- Not measured: the cost of the extra round trips per kept control, and
  handle behaviour after navigation, for a hidden ancestor and for a covered
  control. Known small leak: if as_element() returns None, the handle is not
  disposed before the RuntimeError; the spec says this should never happen.
- Status: built and merged. Behaviour is unchanged on the four fixtures.

## 2026-12-08
- Read-only text input, built on branch readonly-input. This carries out item
  8 of the 2026-12-06 entry: observe() reports a read-only text input as
  text_input_allowed false, so fill on it is meant to return not_actionable.
  That consequence is not built, because actions.py does not exist; it follows
  from the decisions in the actions spec.
  1. text_input_allowed is false for a read-only text_input, and actionable
     stays true. The owner confirmed this; the date of that confirmation is
     Unknown, so no date is given here.
  2. The fix is "and not read_only" in the text_input_allowed expression in
     src/typed_browse/browser/observe.py. Control and the fingerprint code are
     unchanged.
  3. docs/snapshot-spec-milestone1.md section 2 now records the rule, as a new
     bullet after the disabled bullet and in the text_input row of the
     per-type table. This is the spec change item 8 said would come later.
  4. Tests came first: a fixture and a test, then the fix.
- Not decided and not built: the fingerprint rule covers disabled only, so a
  field that becomes read-only does not change the fingerprint. That belongs
  to the loop design and is Unknown. Section 8 of the milestone spec has no
  read-only case; R1 is pinned in tests/test_observe.py only.
- Still stale until merge: docs/actions-spec.md lines 379 to 389 still say a
  read-only input is reported as allowed and that the observe change is not
  built. This entry does not edit them.
- Measured before 8269090: 89 tests pass, ruff check . --no-cache clean, and
  the four old fixtures dump identically to the baseline.
- Source of record: commits 35ab608, 20c9492, 8269090 and 7759137 on branch
  readonly-input, plus 96b28e9 for the progress entry. No PR yet.
- Status: built on the branch and not merged; owner decision recorded.

## 2026-12-08 (continued)
- Documentation corrections after PR #49, on branch readonly-docs-fix. PR #49 is
  merged at 3658c17. The 2026-12-08 entry above still says "No PR yet", "built
  on the branch and not merged", and that lines 379 to 389 of
  docs/actions-spec.md are stale; it stands as written, and this entry corrects
  it. Only documentation changed; no application code or test did.
  1. docs/actions-spec.md: 7cc6e1c removed the pre-merge read-only text at seven
     sites. 9106abc then moved each 2026-12-08 code fact out from under an
     older Owner decision label and gave it a sentence of its own, labelled
     Read from the code (2026-12-08). The owner chose that fix, in reply to the
     recommendation, on 2026-12-08.
  2. The decisions of 2026-12-06 keep their wording, with two exceptions. "It is
     not built." was dropped from the read-only decision, because it described
     the change as it stood on 2026-12-06. The sentence "That describes today's
     behaviour. It holds until the read-only branch lands." was deleted, as the
     recommendation said. The owner did not ask to keep it (Inferred).
  3. README.md and CLAUDE.md now describe main at 3658c17: aaa163d changed the
     README status line, and 7053842 changed the CLAUDE.md status paragraph,
     dropped its note about the stale actions-spec lines and restated the test
     count as verified at 3f45b5b.
- The 2026-12-08 entry says "Measured before 8269090: 89 tests pass". That
  phrase does not name the commit where 89 passing and a clean ruff run were
  verified, which is 3f45b5b, the tip of the merged branch. They are not
  verified at 3658c17, so that stays Inferred until the suite runs on main.
- Not decided: whether to delete origin/readonly-input (owner approval is
  Unknown). The open items of the 2026-12-08 entry are unchanged.
- Source of record: commits 7cc6e1c, aaa163d, 7053842 and 9106abc on branch
  readonly-docs-fix, on top of 3658c17.
- Status: documentation changed on the branch, not yet merged.

## 2026-12-10
- Click action, owner decisions taken on 2026-12-10. They govern slice (a) of
  docs/actions-spec.md section 11, merged in PR #51. Each numbered item below
  is an Owner decision (2026-12-10).
  1. Slice (a) scope is strict: a fresh read, then handles[index], then the
     click, then error mapping. The fingerprint comparison, bad_index, the
     type and disabled checks and a failing fresh read belong to slices (d)
     and (e).
  2. A private _click_handle seam, called directly by cases A5 and A6.
  3. New slice fixtures are committed: click_effects_page.html came in commit
     0778aa0, like 35ab608.
  4. The public name is click; act comes later as the dispatcher.
  5. Timeouts: 1,000 ms in tests and 10,000 ms as the production default,
     kept in the module constant DEFAULT_ACTION_TIMEOUT_MS and passed as
     timeout_ms.
- Slice (a), as merged. Verified by the owner's terminal, per STATUS: PR #51
  merged at 934ebf0 as a Create a merge commit, whose parents are 7baabf9 and
  19e6b7a; the commits are 0778aa0 (fixture), 934220f (tests, A1 to A6) and
  19e6b7a (click action); 3 files, 211 insertions, 0 deletions; 95 tests pass
  and ruff check . --no-cache is clean at 934ebf0; Playwright 1.63.0,
  Chromium 153.0.8010.12, Python 3.14.10.
- The ACT-6 plan for the click action was reviewed and rejected by the owner
  (Verified, in the owner's review; reported in the STATUS of 2026-12-10). It
  added the stale, bad_index, type and disabled checks that belong to slices
  (d) and (e); replaced the approved pydantic model with a dataclass; changed
  the 10,000 ms default to 1,000 ms; put exception text into reason strings;
  ran pytest and ruff although both were forbidden; and labelled itself
  Verified. Standing rule: every file is read from the owner's pasted text
  before it is staged.
- Corrections to earlier entries, stated as corrections and not rewrites. The
  2026-12-08 (continued) entry says "Status: documentation changed on the
  branch, not yet merged" and "Not decided: whether to delete
  origin/readonly-input". Both are out of date. Verified by the owner's
  terminal, per STATUS: that branch merged as PR #50, and readonly-docs-fix,
  readonly-input (local and remote) and origin/actions-spec-3 are deleted.
  The PR #50 merge commit is 7baabf9 (Inferred from git log).
- Documentation pass on branch click-docs from 934ebf0. docs/actions-spec.md
  was edited at the sites the owner approved in the plan review: the opening
  paragraph and sections 1, 2, 3, 8, 9 and 11. The edits are additive where a
  label is historical, and they add the Measured facts, the Read-from-the-code
  hazards and one Unknown. Left alone on purpose: the line "The existing 87
  tests", an owner decision; the section 6 Proposed sentence on a failing
  fresh read; the section 4 measured paragraphs; and all of section 10. The
  commits are not made yet, so no commit hash is named here.
- Hazards in the committed click code, deferred. Read from the code
  (2026-12-10), not Measured: the fingerprint is accepted and unused; an
  out-of-range index raises IndexError; a negative index picks from the end;
  a failing read propagates uncaught; and the hidden-ancestor control is
  still indexed, so case A4 costs a full timeout.
- Whether a timed-out click took effect is recorded by no run. This is
  Unknown.
- Not decided: whether to delete click-action (local and origin). The owner
  has not answered. The open items of the earlier entries are carried
  unchanged.
- Source of record: PR #51 and its commits 0778aa0, 934220f and 19e6b7a
  (Verified by the owner's terminal, per STATUS). The click-docs commits do
  not exist yet.
- Status: documentation changed on the branch, not committed or merged.

## 2026-12-17
- Checkbox rules, slice (b): owner decisions, the merged code, and one
  correction to the 2026-12-10 entry.
  1. Owner decision (2026-12-14): case B5 moves from slice (b) to slice (e),
     because it needs the type check that slice (e) adds. Recorded in
     docs/actions-spec.md section 11, under slice (e).
  2. Owner decision (2026-12-16): the code PR goes first, and docs go on a
     separate branch cut from main. This entry is on branch checkbox-docs,
     cut from main at 1729a1f.
  3. Slice (b) is built and merged in PR #53, merge commit 1729a1f, parents
     2b7160a and 8fdc548. Its commits are 1b5f702 (checkbox fixture),
     0ad3668 (checkbox tests), a3f78b9 (set_checked action) and 8fdc548
     (docstring fix). Verified by the owner's terminal (git log).
  4. _NOT_TAKEN_REASON, the string "the change was attempted and did not
     take", is returned by set_checked on two paths: the message-match path,
     where a Playwright error contains the text "did not change its state",
     and the end-state guard path, where the end-state re-read still differs
     from the wanted state after handle.set_checked returned without
     raising. Read from the code (2026-12-16). Which path B4 takes in a
     test run, and whether any test reaches the end-state guard, is Unknown
     (2026-12-16).
- Correction to the 2026-12-10 entry, stated as a correction and not a
  rewrite. Three statements there say the click-docs work was not committed
  or merged: lines 631 to 632, "The commits are not made yet, so no commit
  hash is named here."; lines 644 to 645, "The click-docs commits do not
  exist yet."; and line 646, "Status: documentation changed on the branch,
  not committed or merged." All three are out of date. git log shows branch
  click-docs merged as PR #52 at 2b7160a, parents 934ebf0 and 45a3848, with
  commits 5f31137 (actions spec), a710478 (decisions entry), c59379c
  (progress entry), 942d628 (CLAUDE.md status) and 45a3848 (README status),
  all dated 2026-12-11. Verified by the owner's terminal (git log).
- Source of record: docs/actions-spec.md section 11 for the B5 move; git log
  for PR #52 and PR #53.
- Status: slice (b) built and merged; this entry was written on branch
  checkbox-docs.

## 2026-12-18
- Slice (c), fill: owner decisions accepted 2026-12-18 on the slice (c) test
  plan, the branch state, and one open question.
  1. Owner decision (2026-12-18), accepted on the slice (c) test plan. A:
     cases C3 and C4 move to slice (e), because both need the not_actionable
     checks that slice (e) adds. B: case C6 and the click half of C8 move to
     the slice that builds act, because click takes no text parameter. C:
     both moves are recorded after the code, which is what this entry and
     the progress entry do. The reasoning for B does not cover C7.
  2. Owner decision (2026-12-18), C7 (fill with a boolean supplied): add it
     as a small tests-only step before any PR is opened. It is expected to
     pass on arrival, because isinstance(True, str) is False, so no change
     to the action is needed; its purpose is to lock the isinstance check
     against a later change to "text is not None", which would let a
     boolean through as text. C7 is not built yet, and passing on arrival is
     an expectation, Unknown (2026-12-18) until a run shows it.
  3. Owner decision (2026-12-18), PR shape: split. A branch fill-code is cut
     at caa7698 for the code PR; fill-action then goes as the docs PR. This
     follows the 2026-12-16 rule (code PR first, docs separate) and does not
     overturn it; slice (c) had put code and docs on one branch, and this
     fixes that. Accepted window: after the code PR merges, main holds fill
     while docs/actions-spec.md still says it is not built, until the docs
     PR merges. Merges use Create a merge commit. Nothing is pushed and no
     branch is created by this entry.
  4. State of the branch, Verified by the owner's terminal: fill-action is
     at 397ea29 with six commits over 9695ef5: 09ae545, caa7698, dae66c6,
     da1cfc2, f229702 and 397ea29. The first two are code and tests; the
     other four are docs. Nothing is pushed.
  5. Label clarification: the moves in item 1 are owner decisions, not
     Unknown. Only C7 was Unknown, and item 2 settles it.
  6. Open question, not a decision: should the documentation for slice (d)
     and later slices keep the append-only shape, where docs/actions-spec.md
     is now 937 lines and CLAUDE.md is 199 of its 200 lines? Older dated
     paragraphs stay as history with correction paragraphs added, and this
     is only workable if each correction sits directly beneath the sentence
     it supersedes. The owner has not decided.
- Source of record: git log for the commit hashes; the 2026-12-18 entry in
  docs/progress.md for slice (c).
- Status: written on branch fill-action, not pushed, not merged.

## 2026-12-18 (continued)
- Slice (c), fill: the code PR is merged. Four records and one correction to
  the entry above; no new owner decision.
  1. PR #55 is merged to main as 2c53eb2, a merge commit with parents
     9695ef5 and d5e2148, equal to origin/main. On main, 104 tests pass and
     ruff check . --no-cache is clean. Verified by the owner's terminal, per
     STATUS.
  2. Branch fill-code (09ae545, caa7698, d5e2148) is merged and pushed, and
     is not deleted. Deleting it needs the owner's approval, and the owner
     has not answered. Not decided.
  3. C7 is built, as the tests-only step of item 2 above, in commit d5e2148
     "Add fill boolean test". It passed on arrival with actions.py
     unchanged. It asserts status error and that the City field still reads
     "Lisbon", and asserts no reason text. Verified by the owner's terminal,
     per STATUS.
  4. At the time of this entry, pytest on fill-action shows 103 tests,
     because d5e2148 is not on that branch. The 104 in CLAUDE.md and
     README.md is Verified on main, and the two numbers are true of
     different things. Verified by the owner's terminal, per STATUS.
- Correction to the entry above, stated as a correction and not a rewrite.
  Item 2 says C7 is "not built yet" and that passing on arrival is Unknown:
  both are out of date, see item 3 here. Item 4 gives fill-action at 397ea29
  with six commits: it has since gained docs commits, and it is still local
  and not pushed, per STATUS. Item 6 gives docs/actions-spec.md as 937
  lines: it is 958 lines at the time of this entry. The window accepted in
  item 3 is now open: main holds fill while docs/actions-spec.md on main
  still says it is not built, until the docs PR merges. The question in
  item 6 is still open and the owner has not decided.
- Source of record: git log for the commit hashes; the 2026-12-18 STATUS for
  PR #55 and the 104 count; the owner's terminal for the 958 lines.
- Status: written on branch fill-action, not pushed, not merged.

## 2026-12-19
- Documentation shape: one owner decision, one scope note, one open question,
  one record and one code read. No earlier entry is edited; the correction to
  item 6 of the 2026-12-18 entry is stated in item 1 here.
  1. Owner decision (2026-12-19): docs/actions-spec.md keeps contract claims
     only. State, meaning what is built, the test counts and the merge
     status, lives in docs/progress.md and STATUS. This closes item 6 of the
     2026-12-18 entry, the open question about the append-only shape. Stated
     as a correction naming item 6, not as an edit to item 6.
  2. Scope note, Owner decision (2026-12-19): this decision is not yet
     applied to existing spec text. Existing state lines stay as dated
     history until a separate spec-cleanup PR. The known ones are Read from
     the code (2026-12-19): lines 26, 38, 42, 80, 125, 438, 462, 788, 844
     and 854 of docs/actions-spec.md. Line 125, "the stale check of slice
     (d) is not built", is now false.
  3. Open question, not a decision: should CLAUDE.md shed its state lines,
     or keep them and accept the churn? Read from the code (2026-12-19):
     CLAUDE.md is 199 of its 200 lines and line 21 says 104 tests; README.md
     line 13 also says 104 tests, while main has 108, per item 4. The owner
     has not decided. Neither file is edited by this work.
  4. Record, Verified by the owner's terminal: PR #57 merged to main as
     975c3a5, a merge commit; a6f5f06 "Add stale check to click, fill and
     set_checked" and 1cff575 sit beneath it in git log. 108 tests pass on
     main. Branch stale-code is merged and pushed and is not deleted;
     deleting it, fill-code and fill-action needs the owner's approval, not
     given.
  5. Read from the code (2026-12-19): the stale reason is the literal "the
     page changed since it was observed", held in _STALE_REASON in
     src/typed_browse/actions.py. It is current behaviour, not an owner
     decision.
- Source of record: git log for the PR #57 merge commit and its parents; the
  STATUS for PR #57 and the 108 count; docs/actions-spec.md for the listed
  lines; src/typed_browse/actions.py for _STALE_REASON.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-19 (continued)
- Slice (e), the not_actionable checks: five owner decisions taken 2026-12-19,
  accepted at plan review, then the merged code, the records and two
  corrections. Earlier entries are not edited; the corrections are stated as
  corrections and not rewrites.
  1. Owner decision (2026-12-19): the check order in click, set_checked and
     fill is input validation, fresh read, stale compare, index range, type
     pairing, disabled, read-only (fill only), act. Stale stays before
     bad_index, as section 6 of docs/actions-spec.md already decides. A
     detached node still maps to stale at act time through the message match;
     there is no connectedness pre-check.
  2. Owner decision (2026-12-19): an index below 0 or at or above the control
     count returns bad_index. A negative index no longer picks from the end,
     and an out-of-range index no longer raises IndexError.
  3. Owner decision (2026-12-19): the type pairing is click on link and
     button, set_checked on checkbox, and fill on text_input. Any other
     pairing returns not_actionable.
  4. Owner decision (2026-12-19): the reason strings are fixed literals that
     never contain supplied text: bad_index "the index is outside the page's
     controls"; wrong type "that action does not apply to this control
     type"; disabled "the control is disabled"; read-only "the text input is
     read-only". Their constants are _BAD_INDEX_REASON, _WRONG_TYPE_REASON,
     _DISABLED_REASON and _READ_ONLY_REASON, next to _STALE_REASON in
     src/typed_browse/actions.py.
  5. Owner decision (2026-12-19): in set_checked the checks run before the
     already-set shortcut, so a disabled checkbox that already matches
     returns not_actionable.
- Record, Verified by the owner's terminal: PR #63 is merged to main as
  f991591, a merge commit with parents 132c11f and 803f5b6. Its commits are
  1eb9df4 "Add not actionable tests" (tests/test_not_actionable.py, 354 lines,
  19 tests) and 803f5b6 "Add not actionable checks"
  (src/typed_browse/actions.py, 64 insertions, 13 deletions). On main, 127
  tests pass and ruff check . --no-cache is clean. Cases B5, C3, C4, E1, E2
  and E3 are covered, plus a negative-index case, the pairwise order cases
  and two wrong-type cases for set_checked and click. Eight merged branches
  (fill-code, fill-action, stale-code, stale-docs, spec-cleanup,
  claude-md-state, readme-status, progress-entry) were deleted locally and on
  origin with the owner's approval. Branch not-actionable is merged and not
  deleted; deleting it needs the owner's approval.
- Corrections to earlier entries, stated as corrections and not rewrites. The
  2026-12-19 entry, item 4, says deleting fill-code, fill-action and stale-code
  needs the owner's approval, not given. That approval is now given and the
  three branches are deleted, as recorded above. The hazards listed under
  2026-12-10 as deferred, an out-of-range index raising IndexError and a
  negative index picking from the end, are fixed by the code in PR #63.
- Source of record: git log from the owner's terminal for the PR #63
  merge commit and its parents; the owner's terminal for the 127 count,
  the clean ruff run and the branch deletions;
  src/typed_browse/actions.py for the reason constants and helper names;
  docs/actions-spec.md section 6 for stale before bad_index.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-19 (after PR #68)
- Detached nodes, the fresh-read guard, the negative-index guard and the
  visibility check: seven numbered items (four records, one open item that
  carries a code read, and two code reads), then two open-item bullets and
  one correction. Earlier entries are not edited; the correction is stated
  as a correction and not a rewrite.
  1. Record, per the owner's STATUS: PR #65 added two detached-node tests
     at commit 55cf9ed; merge b943efb (Inferred from git log), commit title
     "Add detached node tests" (Inferred from git log). fill on a node
     detached by reload returns stale with reason "the element is not
     attached", and set_checked on a node detached by removal returns the
     same. On the owner's terminal 129 tests passed.
  2. Record, Verified by the owner's terminal: a probe showed that
     is_checked on a handle held across a reload raises a Playwright Error
     whose text is "ElementHandle.is_checked: Execution context was
     destroyed, most likely because of a navigation".
  3. Open item (2026-12-19). Read from the code (2026-12-19):
     _set_checked_handle does not match that message, so the case falls to
     the fallback branch at line 185 of src/typed_browse/actions.py, which
     returns error with the inline literal "the change failed". No constant
     holds that literal; the branch's constants are _NOT_TAKEN_REASON "the
     change was attempted and did not take" and _READ_FAILED_REASON "the page
     could not be read". Owner decision (2026-12-19): recorded as
     an open item, no code change now.
  4. Record, per the owner's STATUS: PR #66 merged at 18e863f (Inferred
     from git log), commit b376075, title "Guard the fresh read" (Inferred
     from git log). click, set_checked and fill catch only
     PlaywrightError around the fresh read and return error with
     _READ_FAILED_REASON "the page could not be read"; any other exception
     still propagates; 133 tests passed.
  5. Read from the code (2026-12-19): the negative-index guard is explicit,
     0 <= index < control_count, in _bad_index_result, called before any list
     access in all three actions; no code change.
  6. Record, Verified by the owner's terminal: PR #68 is merged as 6104ec0,
     a merge commit with parents 18e863f and 6ae40db. Inferred from git log:
     its commit title is 6ae40db "Skip controls with hidden ancestors".
     observe() now indexes a control only if
     element.checkVisibility({visibilityProperty: true}) is true, with no
     fallback. Measured by a probe on the owner's terminal with
     Playwright 1.63.0 and Chromium 153.0.8010.12: plain checkVisibility()
     returned false for display: none grandparents, hidden ancestors, closed
     <details> and content-visibility: hidden; the visibilityProperty option
     also returned false for a visibility: hidden ancestor and true for a
     child that sets visibility: visible. Zero-size boxes and opacity: 0 stay
     indexed by decision; checkOpacity and contentVisibilityAuto were
     deliberately not used. Other gaps: the fingerprint covers disabled only;
     fieldset and aria-disabled are not detected; neither zero-size boxes nor
     opacity: 0 has a fixture or a test.
  7. Read from the code (2026-12-19): test
     test_a4_click_effects_page_hidden_ancestor_button was retired from
     tests/test_actions.py (16 lines removed at 6ae40db, Inferred from git
     log, git show --stat) and replaced by
     test_hidden_ancestor_button_is_not_indexed in tests/test_observe.py
     (line 211). Per the owner's STATUS: 142 tests passed (127 + 2 + 4 + 10
     - 1 = 142), and main is 6104ec0.
- Open items (2026-12-19), no code change now. (a) A Playwright TimeoutError
  from the fresh read is caught by except PlaywrightError and returns error
  with _READ_FAILED_REASON (Inferred: TimeoutError subclasses Error; no test
  measures it). Whether a navigation race that surfaces as a read timeout
  should count as stale is a loop-layer question, to be settled in
  docs/actions-spec.md before act. (b) Unmeasured: handle disposal on a
  failed read, stale or refused return; a non-integer index; other real read
  failures (crashed page, navigation race). (c) observe() gaps: the
  fingerprint covers disabled only; fieldset and aria-disabled are not
  detected.
- Open item (2026-12-19): tests/test_fresh_read_failure.py,
  tests/fixtures/hidden_ancestor_page.html and tests/test_hidden_ancestor.py
  were written with LF; Git warns it will convert to CRLF. Decision pending:
  normalize the three files or accept LF in tests.
- Corrections to earlier entries, stated as corrections and not rewrites. The
  2026-12-19 (continued) entry says "Branch not-actionable is merged and not
  deleted; deleting it needs the owner's approval." STATUS records the branch
  as deleted (Verified); only main remained before the docs branch was cut.
- Source of record: git log for PR #65, PR #66 and PR #68 and their commits
  55cf9ed, b376075, 6ae40db and 6104ec0 (parents 18e863f and 6ae40db); per
  the owner's STATUS for the test counts 129, 133 and 142; the owner's
  terminal for the probe outputs and the 6104ec0 merge;
  src/typed_browse/actions.py for _READ_FAILED_REASON, _NOT_TAKEN_REASON, the
  fallback literal, _bad_index_result and the read guards;
  src/typed_browse/browser/observe.py for checkVisibility;
  tests/test_observe.py for the case that replaced A4;
  tests/test_hidden_ancestor.py for the visible-ancestor cases.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-20
- Line endings, test commands, CLAUDE.md non-ASCII and the docs commits: five
  records, no code change. Earlier entries are not edited; the open item on
  line endings is closed as a correction, not a rewrite.
  1. Record, Verified by the owner's terminal: core.autocrlf is true, and
     git ls-files --eol shows i/lf w/crlf for docs/decisions.md,
     tests/test_fresh_read_failure.py, tests/test_hidden_ancestor.py and
     tests/fixtures/hidden_ancestor_page.html. The three test files are
     stored as LF like the docs; the Git warning was autocrlf converting on
     add. The open item "line endings" in the 2026-12-19 (after PR #68)
     entry is closed, stated as a correction and not a rewrite, with no
     code change.
  2. Record, Verified by the owner's terminal: plain uv run pytest -q and
     uv run --no-sync ruff check . --no-cache pass on the docs branch, 142
     tests; uv run playwright install chromium ran with no output; the
     shell history shows .venv\Scripts\python.exe -m playwright install
     chromium. The doubt that the uv run commands may not work is closed.
  3. Record, Verified by the owner's terminal: CLAUDE.md has 12 non-ASCII
     characters, on lines 1 and 11 (em dash), 38 (eight arrows and an
     ellipsis) and 82 (a multiplication sign), not only on lines 1 and 11
     as STATUS said. They are old text, left unfixed; the rule is pure
     ASCII for new text.
  4. Record, Verified by the owner's terminal: the docs commits d169589,
     e797691, 740dbe7, 0a2171e and 5bf4cd7 on branch
     docs-visibility-and-guards, not pushed, not merged.
  5. Record: PR #67 is not in this history; its content is Unknown.
- Source of record: the owner's terminal for core.autocrlf, git ls-files
  --eol, the pytest and ruff runs, the browser install, the shell history,
  the CLAUDE.md character count and the docs commits; STATUS for the claim
  that non-ASCII was only on lines 1 and 11; git log for the branch.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-20 (read timeout)
- Read timeout mapping and the next work: four items (three records and one
  open item), no code change. Earlier entries are not edited; item 4 is
  stated as an open item, not a rewrite of the 2026-12-20 entry above.
  1. Record, owner decision (2026-12-20), no code change: a read timeout from
     the fresh read, including one from a navigation race, maps to `error`
     with `_READ_FAILED_REASON`. The owner chose it by saying to follow the
     recommendation. Written in docs/actions-spec.md section 9, commit
     043910d "Settle the read timeout mapping" on branch read-timeout-spec.
  2. Record: no test or probe measures a navigation race; it stays Unknown
     and stays under the "Unmeasured" paragraph in section 9. Revisit `stale`
     for this case only if a loop slice needs it.
  3. Record, per the owner's message "lifted": the coding stop is lifted.
     `act` is the next work; nothing is built yet.
  4. Open item, Unknown: item 1 of the "## 2026-12-20" entry above says the
     Git warning was autocrlf converting on add. The owner has not confirmed
     that they saw that warning. STATUS records only that autocrlf is true
     and shows i/lf w/crlf. Stated as an open item, not a rewrite of that
     entry.
- Source of record: docs/actions-spec.md section 9 and git log for commit
  043910d on branch read-timeout-spec; the owner's STATUS for core.autocrlf
  and git ls-files --eol.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-20 (act)
- `act`, its tests and the docs commits: six items (five records and one open
  item), no other code change. Earlier entries are not edited; item 4 states
  the open item instead of rewriting the entry above.
  1. Record, Verified by the owner's terminal: PR #71, merge 4d4cf79, commit
     d34fe46 "Add the act dispatcher", adds `act` and tests/test_act.py (9
     tests); 151 tests pass; ruff clean. Signature:
     `act(page, fingerprint, index, kind, text=None, wanted=None,
     timeout_ms=DEFAULT_ACTION_TIMEOUT_MS)`. Four argument checks run before
     any page read, then delegation unchanged to click, set_checked or fill.
     It never retries and never returns `blocked`.
  2. Record, Proposed, not owner decisions: the four reason wordings, the
     annotation `kind: str` (`ActionKind` exists at actions.py line 33 but
     `act` does not use it), and the argument-mismatch checks beyond C6. Claude
     Code applied before the plan text reached the web review (Inferred from
     its report), so the design was reviewed on the diff and the tests, not
     on the plan text. No separate owner yes is recorded for these choices.
  3. Record, Verified by the owner's terminal: git add of tests/test_act.py
     printed "LF will be replaced by CRLF the next time Git touches it".
  4. Open item, Unknown: item 4 of the "## 2026-12-20 (read timeout)" entry
     is still open. Item 3 above shows the warning occurs on add; it does not
     show that the owner saw it for the three earlier test files. Stated as
     an open item, not a rewrite.
  5. Record: gaps in tests/test_act.py: no test supplies only `wanted` to a
     click; no stale, not_actionable or bad_index result is tested through
     `act`; the never-blocked test covers only the success path.
  6. Record, Verified by the owner's terminal: docs commits 1071f82 "Update
     the actions spec for act", 6ef0af2 "Correct stale act statements in the
     spec" and 1ab74ae "Bring the progress record up to date for act", on
     branch document-act, not pushed, not merged.
- Source of record: the owner's terminal for the merge, the commit, the test
  and ruff runs, the git add warning, the test gaps and the docs commits;
  git log for the branch; src/typed_browse/actions.py line 33 for
  `ActionKind`.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-20 (act tests)
- The act test gaps and their docs: five items (two records, one correction,
  one proposed record and one open item), no code change. Earlier entries
  are not edited; item 2 states a correction and item 5 an open item instead
  of rewriting any entry.
  1. Record, Verified by the owner's terminal: PR #72, merge f611f71, brought
     the docs up to date for `act`; branch document-act was deleted locally
     and on origin. PR #73, merge 03d12fd, commit 1634692 "Close the act test
     gaps": 11 new test cases in tests/test_act.py (20 cases in 15
     functions) and one added sentence in the module docstring of actions.py
     naming `act`; no change to `act` itself; 162 tests pass; ruff clean;
     branch act-test-gaps deleted locally and on origin.
  2. Correction to item 5 of the "## 2026-12-20 (act)" entry, stated as a
     correction and not a rewrite: that item lists three gaps in
     tests/test_act.py (click with only wanted; stale, not_actionable and
     bad_index through act; never-blocked on the success path only). PR #73
     closed all three. Verified for the merge from the owner's terminal; Read
     from the tests for the coverage.
  3. Record, Read from the tests: one gap remains. not_actionable through act
     is covered for a click on a disabled button only; set_checked and fill
     on a disabled control through act are not covered. No code change.
  4. Record, Proposed, unchanged: the four reason wordings, the annotation
     kind: str and the argument-mismatch checks are still not owner
     decisions. No separate owner yes is recorded for them.
  5. Open item, Unknown, unchanged: item 4 of the two 2026-12-20 entries
     ("(read timeout)" and "(act)") about whether the owner saw the Git
     warning for the three earlier test files is still open. Stated as an
     open item, not a rewrite.
- Source of record: the owner's terminal for the merges, commits, 162 test
  count, ruff run and branch deletions; Read from tests/test_act.py for the
  remaining gap; docs/decisions.md item 5 of the "(act)" entry above.
- Status: documentation changed on the branch, not pushed, not merged.

## 2026-12-21 (agent loop)
- The agent loop, first stale slice: seven items, no code change. Earlier
  entries are not edited.
  1. Record, Verified by the owner's terminal: PR #75, merge 74dd7bb,
     commits ca74ac1 "Add agent loop tests" and 4595787 "Add agent loop";
     173 tests pass; ruff clean. Branch stale-loop deleted locally and on
     origin with the owner's approval.
  2. Record, Proposed, not owner decisions: the names Decision,
     DecisionSource, LoopResult and run; the Decision shape (kind: str,
     index, text, wanted); the wordings "the step limit was reached" and
     "the page could not be read".
  3. Record, owner answers at plan review (owner chose option a by
     proceeding): Q1 the loop returns blocked when max_steps is spent; Q2
     done carries act's reason and is not a verified pass because no
     verifier ran; Q3 not_actionable, bad_index and error from act all end
     the run as error; Q4 max_steps is a required keyword argument with no
     default.
  4. Record: Q5, re-observe at the start of the next step after stale, was
     applied as option a; the owner's own answer is not recorded. This
     stays an open item, Unknown.
  5. Record, Read from the code: blocked is now produced by the loop for its
     own step bound, while the actions spec says only the policy wrapper
     produces blocked from act. These do not conflict, because act still
     never returns blocked; the spec's wording is about act's results.
     Whether the loop producing blocked should be written into
     docs/actions-spec.md is an open item for the owner.
  6. Open item, Unknown: item 4 of the two 2026-12-20 entries (the autocrlf
     warning) is still unanswered; Git warned again on add of both new
     files.
  7. Not decided, unchanged: how a loop measures page change for
     inert-action counting; whether a read timeout or a set_checked reload
     error should become stale in the loop.
- Source of record: the owner's terminal for the merge, the commits, the 173
  count, the ruff run and the branch deletion; git log;
  src/typed_browse/agent/loop.py and tests/test_agent_loop.py for the code
  reads; docs/actions-spec.md for the spec wording.
- Status: written on branch loop-docs, not pushed, not merged.

## 2026-12-21 (act disabled tests)
- The act disabled control tests: five items, no code change. Earlier entries
  are not edited; the bullet after the list states a correction.
  1. Record, Verified by the owner's terminal: PR #77, merge 76364d6, commit
     7663082 "Add act disabled control tests"; 175 tests pass; ruff clean.
     Branch act-disabled-tests deleted locally and on origin with the owner's
     approval. PR #76 (d94d163) merged the loop docs; branch loop-docs is
     deleted.
  2. Record, Read from the tests: two cases added to tests/test_act.py,
     test_act_fill_disabled_email_is_not_actionable and
     test_act_set_checked_disabled_box_is_not_actionable. They passed on
     arrival because actions.py already refuses a disabled control for every
     kind. The remaining act gap is closed; tests/test_act.py holds 22 cases.
     The spec correction is in docs/actions-spec.md section 11, commit
     d2208b1.
  3. Record, owner decisions on the plan, taken as the recommended options by
     proceeding: separate functions; set_checked with wanted=False; checks via
     input_value and a fresh observe. Recorded as taken by proceeding, not as
     explicit answers.
  4. Open items, Unknown, unchanged: Q5 (re-observe after stale, applied as
     option a, owner answer not recorded); the autocrlf warning question (Git
     warned again on add); whether the loop producing blocked for its own
     bound becomes an owner decision (Proposed in the spec); PR #67 unknown.
  5. Not decided, unchanged: how a loop measures page change for inert-action
     counting; whether a read timeout or a set_checked reload error should
     become stale in the loop.
- Correction to the "## 2026-12-21 (agent loop)" entry, stated as a
  correction and not a rewrite: it ends "Status: written on branch loop-docs,
  not pushed, not merged", which is out of date: loop-docs merged as PR #76
  (d94d163). The old text is not edited.
- Source of record: the owner's terminal for the merges, the commits, the 175
  test count, the ruff run and the branch deletions; tests/test_act.py and
  docs/actions-spec.md for the reads; docs/decisions.md item 4 of the "(agent
  loop)" entry above for the open items.
- Status: written on branch act-disabled-docs, not pushed, not merged.

## 2026-12-21 (policy guard)
- The policy guard, first slice: five items, no code change. Earlier
  entries are not edited.
  1. Record, Verified by the owner's terminal: PR #79, merge 9912ebe, commits
     9cda251 "Add policy guard tests" and 9d6fe67 "Add policy guard"; 186
     tests pass; ruff clean. Branch policy-guard deleted locally and on
     origin with the owner's approval. PR #78 (17e09dc) merged
     act-disabled-docs.
  2. Record, Read from the code: guarded_act in
     src/typed_browse/policy/guard.py is the first producer of blocked from
     act, as docs/actions-spec.md section 3 requires. Signature, equality
     match after casefold and whitespace collapse, skip on missing index or
     null label, blocklist required and keyword-only with no default
     contents, reason "the label is on the blocklist", snapshot.fingerprint
     passed to act.
  3. Record, owner decisions on the plan, taken as the recommended options by
     proceeding (Q1 to Q5 and Fix A: no separate fingerprint argument), not
     as explicit answers. Names and wordings are Proposed, not owner
     decisions.
  4. Record: the loop is not wired to the wrapper; loop.run still maps
     blocked to error. A null-label control passes the check. Blocklist
     contents and source, URL allowlist and recording of refusals stay
     Unknown.
  5. Open items carry unchanged: loop Q5 (applied as option a, owner answer
     not recorded); the autocrlf warning question (Git warned again on add
     of tests/test_policy_guard.py and guard.py); whether the loop producing
     blocked for its own bound becomes an owner decision; PR #67 unknown.
- Correction to the "## 2026-12-21 (act disabled tests)" entry, stated as a
  correction and not a rewrite: it ends "Status: written on branch
  act-disabled-docs, not pushed, not merged", which is out of date: it
  merged as PR #78 (17e09dc). The old text is not edited.
- Source of record: the owner's terminal for the merge, the commits, the 186
  count, the ruff run and the branch deletion; git log;
  src/typed_browse/policy/guard.py and tests/test_policy_guard.py for the
  code reads; docs/actions-spec.md section 3 for the blocked rule.
- Status: written on branch policy-docs, not pushed, not merged.

## 2026-12-21 (loop policy wiring)
- The loop wired to the policy guard: four items, no code change in this
  entry. Earlier entries are not edited.
  1. Record, Verified by the owner's terminal: PR #81, merge 2e5e0af,
     commits e7d32e1 "Test the loop with the policy guard" and 9336a74 "Run
     the policy guard in the loop"; 195 tests pass; ruff clean, both run on
     main after the PR #81 pull.
  2. Record, owner decisions on the plan, taken as the recommended options:
     Q1 run takes a required keyword-only blocklist; Q2 the loop reuses
     blocked and the causes are told apart by reason; Q3 the tests patch
     loop.guarded_act, plus two tests with the real guard; Q4 a blocked
     result ends the run at once. Names and wordings are Proposed, not
     owner decisions.
  3. Record: loop Q5 (re-observe at the start of the next step after
     stale) was confirmed by the owner on 2026-12-21. This closes the open
     item carried in the "(agent loop)", "(act disabled tests)" and
     "(policy guard)" entries above.
  4. Open items carry unchanged: whether the loop producing blocked for its
     own step bound becomes an owner decision (Proposed); a null-label
     control passes the label check; blocklist contents and source, URL
     allowlist and recording of refusals are Unknown; the autocrlf warning
     question; PR #67 unknown.
- Correction to the "## 2026-12-21 (policy guard)" entry, stated as a
  correction and not a rewrite: its item 4 says the loop is not wired to
  the wrapper and loop.run still maps blocked to error. That is out of
  date as of PR #81. The old text is not edited.
- Source of record: the owner's terminal for the merge, the commits, the
  195 count and the ruff run; git log; src/typed_browse/agent/loop.py and
  tests/test_agent_loop.py for the code reads.
- Status: written on branch loop-policy-docs, not pushed, not merged.

## 2026-12-22 (loop done handling and inert actions)
- Two loop changes: three items, no code change in this entry. Earlier
  entries are not edited.
  1. Record, Verified by the owner's terminal: PR #83, merge 9053903,
     commits f26fe18 and 033b16c; PR #84, merge 17fdddd, commits a17a90d
     and 2261c97; 207 tests pass and ruff is clean on main after PR #84.
  2. Record, owner decisions on inert actions (2026-12-22): compare the
     whole snapshot, excluding observation_id; max_inert_steps is required
     and keyword-only, with no check for values below 1; at the limit the
     run ends as blocked with "the page did not change after repeated
     actions"; a stale step resets the counter; a source blocked
     suggestion is out of scope.
  3. Open: the wording "the source suggested done" stays Proposed. Whether
     the loop producing blocked for its own step bound becomes an owner
     decision also stays open.
- Status: written on branch loop-run-docs, not pushed, not merged.

## 2026-12-22 (tidy layout)
- Four owner decisions. The only edit to earlier text replaces two non-ASCII
  dashes with ASCII hyphens.
  1. The reason "the source suggested done" stays as written.
  2. The loop returns blocked when its step bound is spent. The policy wrapper
     stays the only producer of blocked from act.
  3. The development context document moved to docs/development-context.md.
     The empty packages api, demo_mode, eval, jev, llm and store are removed,
     and each returns with its first code. verify stays.
  4. The hidden input and input edge case fixtures now have names ending in
     _page. The case IDs are unchanged.
- Status: written on branch tidy-layout, not pushed, not merged.

## 2026-12-23 (hotel verifier)
- Five owner decisions, built in PR #87.
  1. The verifier reads the page through its own Playwright calls, not
     through observe().
  2. It returns a pass flag and a list of the failed checks.
  3. A page that cannot be read is a failed verdict, not a raised error.
  4. The caller runs it after the loop ends. The loop does not know about it.
  5. It is one hotel function taking city, filters and property. A shared
     rule format waits for a second case.

## 2026-12-23 (Jev model, endpoint and next step)
- Four owner decisions. No code change in this entry.
  1. The model is pinned as jev-1.16.0, not an alias, so the version does not
     change without a change on our side.
  2. Requests use the default endpoint, api.typesafe.ai, not the US-only one.
  3. CLAUDE.md is updated to point at docs/jev-contract.md in place of the
     unknown contract status.
  4. The next slice is a fake Jev.
- Status: written on branch jev-contract-docs, not pushed, not merged.

## 2026-12-24 (Jev response validation)
- Three owner decisions, built in PR #91.
  1. A response whose probabilities sum more than 0.02 away from 1 is
     rejected. The tolerance is ours; the TypeSafe docs give none.
  2. An unexpected field in a response rejects the whole response.
  3. The response model name is not checked for now.
- Status: written on branch fake-jev-docs, not pushed, not merged.

## 2026-12-24 (Jev decision source)
- Four owner decisions, built in PR #93.
  1. Jev is offered click, check, uncheck, done and blocked. Typing waits for
     the text helper.
  2. An invalid response ends the run as error, with no action.
  3. With more than 255 possible targets, the first 255 by index are offered.
  4. Current values of text inputs are sent to Jev.
- Status: written on branch jev-source-docs, not pushed, not merged.

## 2026-12-25 (offline hotel run)
- Five owner decisions, built in PR #95.
  1. The test fills the city before the loop starts and claims no typing
     coverage.
  2. A passing run ends as done with "the source suggested done" and passes
     the verifier with no failed checks.
  3. max_steps is the number of scripted decisions plus 2, and
     max_inert_steps is 3.
  4. The verifier's four checks are unchanged.
  5. A second test covers done suggested too early, which the verifier fails.
- The blocklist in the test is local to it. The real blocklist contents are
  still open.
- Status: written on branch hotel-run-docs, not pushed, not merged.

## 2026-12-25 (Jev HTTP client)
- Six owner decisions, built in PR #97, taken as the recommended options.
  1. The client uses httpx, which was already a dependency.
  2. Tests stay offline by passing the client a mock transport.
  3. The timeout is 30 seconds and can be changed by the caller.
  4. A failed request ends the run as error with no action. The message gives
     the status or cause, never the key or the response body.
  5. Retry on 429, 529 and timeouts is left to a later change.
  6. The caller passes the API key. The client reads no key from the
     environment or .env.
- Status: written on branch jev-client-docs, not pushed, not merged.

## 2026-12-26 (typing through a text helper)
- Six owner decisions, built in PR #99, taken as the recommended options by
  proceeding, not as explicit answers.
  1. The loop asks the helper only after the field passes the label check.
  2. No text ends the run as blocked, with no action.
  3. Invalid text ends the run as error, with no action.
  4. The helper receives only the goal and the field label.
  5. Jev is offered every fillable text input, including ones that hold text.
  6. A new hotel test types the city. The two earlier tests are unchanged.
- Status: written on branch typed-text-docs, not pushed, not merged.

## 2026-12-26 (decision provider change and rename)
- The owner replaced Jev with Perplexity Decider v1.3 on NVIDIA NIM and asked
  for the old names to be removed.
  1. The project is MenuBrowse, package menu_browse.
  2. Git history and past log entries stay as they are.
  3. The Browser Use credit stays and the TypeSafe credit is removed.
  4. The live script reads NVIDIA_API_KEY, loaded by uv run --env-file .env.
  5. state is sent to NVIDIA as a JSON string.
- Status: written on branch menu-browse-docs, not pushed, not merged.

## 2026-12-27 (first live run)
- The owner ran one live run against NVIDIA on the local hotel page.
- The full run has not passed. What to do about the timeout is not yet decided.

## 2026-12-27 (decision call retry)
- Owner decisions, built in PR #107.
  1. Only the decision call is retried, never a browser action.
  2. Timeouts and status 429, 500, 502, 503 and 504 are retried.
  3. At most two retries, after 1 then 2 seconds.
  4. A call that still fails ends the run as error.
- 529 is not retried.
- Status: written on branch retry-docs, not pushed, not merged.

## 2026-12-28 (action history)
- Owner decisions, built in PR #110, taken as the recommended options by
  proceeding, not as explicit answers.
  1. Recent actions are sent to the decider with each request.
  2. An entry holds the operation, control type, label and whether the page
     changed. It never holds typed text.
  3. The last 10 entries are sent, and the number can be changed.
- Status: written on branch history-docs, not pushed, not merged.

## 2026-12-29 (trace store and offline replay)
- Owner decisions, taken as the recommended options. Built in PR #113. The
  code was written before a spec or plan was reviewed, and was reviewed from
  the diff.
  1. SQLite through stdlib `sqlite3` in `src/menu_browse/store/`. `store/` is
     the only database access and `agent/` has no SQL. No new dependency.
  2. Requests, replies, latency, tokens, helper text, run result and verifier
     verdict are stored. The key and request headers are not.
  3. Every decider attempt is one row. Replay serves the successful reply or
     the final failure, and never retries.
  4. Replay matches calls in order on kind, model, prompt version, state and
     questions, with no normalization.
  5. Identical requests are served in recorded order. Only retryable failures
     are grouped with the call that follows.
  6. A mismatched, missing or unused call ends the replay as error with a
     nonzero exit code, even if the verifier passes.
  7. Only finished record runs can be replayed.
  8. Scope is provider calls, run result and verdict, with no per-step events.
  9. Database files live in gitignored `traces/`. Replay reads no key.
  10. The decider and the text helper both have replay implementations. Retry
      rules are unchanged and 529 is not retried.
  11. The independent verifier decides pass or fail on replay.
- Status: written on branch trace-replay-docs, not pushed, not merged.

## 2026-12-30 (synthetic demo recording)
- The committed demo, `demo/hotel.sqlite`, is a synthetic SQLite recording
  made with the fake decider and the fake text helper. No live replies are
  committed.
- Reason: the NVIDIA API Trial Terms of Service (v. September 19, 2025)
  section 4.2 restricts distributing Generated Content, while section 6.3
  says the user owns it unless an accompanying license says otherwise.
  Publishing is not clearly permitted. This is not legal advice.

## 2026-12-31 (eval cases and offline report)
- Accepted by the owner after reviewing the result.
  1. The report covers all 20 cases, E01 to E20.
  2. No timing or cost columns. It states provider calls 0 and cost none.
     Fake milliseconds and fake tokens are not measurements.
  3. Freshness is checked by rerunning the cases and comparing the full text,
     not by a source hash alone.
  4. The blocklist stays an exact match on the normalised label, so `Pay now`
     is allowed. Known limitation, no source change.
  5. No aggregate pass count in the report, to avoid a pass-rate reading.
- E13 sets the chosen option to 0.1 and one other offered option to 0.9, so
  the probabilities sum to 1 and the highest-probability check fires.
- E08 makes 8 decider asks for 9 steps: the inert check runs before the
  source is asked on the final step.

## 2026-12-31 (Wikipedia verifier)
- Accepted by the owner after review, built on branch wikipedia-verifier
  (not pushed, not merged). The pass rules are recorded here because docs/
  evaluation.md does not exist yet.
  1. Offline tests reach a Wikipedia URL through Playwright page.route with a
     local fixture. No test uses the network.
  2. The caller passes both path and display title. The verifier does not
     normalise a title into a URL. Both paths are percent-decoded before
     comparing.
  3. The query must be empty; a fragment is ignored.
  4. Host is exactly en.wikipedia.org with no port, https only.
  5. Pass needs the exact URL, a visible #firstHeading equal to the title, and
     no visible .noarticletext notice. Exact URL alone is not enough.
  6. A redirect to the canonical path passes; the final URL is what is judged.
  7. A missing-article page passes the URL and title checks and fails only
     NO_ARTICLE.
  8. The fixture article is invented (Marigold Lantern), so no Wikipedia text
     is copied.
- Still Unknown, check on an opt-in live run before W01/W02: that the live
  page uses #firstHeading and .noarticletext.

## 2026-12-31 (step events and text helper call cap)
- Accepted by the owner, built on branch trace-events (not merged when this
  entry was written). This supersedes item 8 of the 2026-12-29 entry, which
  said the trace scope had no per-step events.
  1. The scripts pass a cap of 3 helper calls per run. `loop.run` takes
     `max_field_text_calls`, default None for no cap.
  2. Failed helper calls count toward the cap.
  3. A call over the cap ends the run as blocked, and no helper call is made.
  4. Events hold no labels, typed text or confidence.
  5. Exceptions raised by the event sink propagate and are not swallowed.
  6. Replay runs record no events.
  7. The synthetic demo was regenerated, and its database now holds events.

## 2026-12-31 (offline trace inspector)
- Accepted by the owner, built on branch inspector (commit 463225a, not
  merged when this entry was written). This closes open decision D12
  (inspector UI approach) in docs/development-context.md. It departs from
  assumption A03 (FastAPI backend) and recommendation R05 (SSE live log):
  the page has no server and no script.
  1. The inspector is a static HTML file with no server and no script.
     scripts/inspect_run.py renders one recorded run from a read-only
     database.
  2. It reads through `store/readonly.py` in SQLite read-only mode and
     never uses TraceStore.
  3. Output must end in .html, else the script exits 2 and writes nothing.
     The default output is `traces/inspector.html`.
  4. Emails and phone numbers in stored text are redacted. Numbers and
     plain decimals are not.
  5. The package is `inspector/`.

## 2027-01-02 (URL allowlist and shared label blocklist)
- Accepted by the owner, built on branch url-allowlist (commit c763ac3,
  not merged when this entry was written). This replaces item 4 of the
  2026-12-31 (eval cases and offline report) entry, which kept the blocklist
  as an exact match on the normalised label so `Pay now` was allowed.
  1. URL rule in `policy/urls.py`: an allowlist entry is
     `(scheme, host, port)`. The scheme must be http or https, and scripts
     list https only. The host matches exactly and case-insensitively, with
     no subdomains, suffixes or trailing dot. No port in an entry means the
     scheme's default port (443 for https, 80 for http) only. Any userinfo
     is rejected. `is_allowed` returns False for an empty or non-string URL.
  2. The check runs in `guarded_act` before the label check, after each
     observe and before the source is asked, and once more when the run ends
     for any reason. A violation ends the run blocked with "the URL is not on
     the allowlist" and no action runs.
  3. New tabs are blocked, not adopted. Any new tab in the context is closed
     and ends the run blocked with the same reason. A tab that existed when
     the run started stays open and does not block it.
  4. Blocklist in `policy/blocklist.py`: `BLOCKLIST` is one shared constant
     used by all scripts. The words and phrases are: pay, payment, buy,
     purchase, place order, place your order, order now, checkout,
     add to cart, confirm booking, book now, reserve.
  5. Matching rule: casefold, remove zero-width characters, and treat
     punctuation and hyphens as separators. An entry matches whole words or
     contiguous word sequences. Any label containing the word "pay" is
     blocked, so "Pay now", "Payment" and "Pay-now" all block. Separately,
     "check out" blocks only when the whole label is those two words with a
     space, so "Check-out" and "Check out date" pass. "Display" and "Border"
     pass because matching is on whole words, not substrings.
