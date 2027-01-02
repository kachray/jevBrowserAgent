# Progress

## 2026-10-12 - T01 scaffold
- Created: pyproject.toml, README.md, NOTICE, .env.example, src/typed_browse package
  skeleton (10 empty subpackages), tests/, docs/progress.md, docs/decisions.md.
- No logic. No provider code. Jev contract still Unknown; client blocked on
  docs/jev-contract.md (not written - contract unverified).
- Development-context doc remains at repo root; move to docs/development-context.md
  pending owner approval.
- NOTICE license text pending owner decision (D11).
- Verification: uv sync, import check, pytest, ruff - output recorded in session report.

## 2026-11-14 - snapshot spec and fixtures
- Snapshot Milestone 1 spec is complete through section 8 (test cases, including two
  fingerprint golden vectors). Sections 7 and 8 merged to main in PRs #6 and #8.
- Three local HTML fixtures added under tests/fixtures/: basic_page.html,
  hidden_input_case.html, disabled_submit_page.html. Merged to main in 04d8814.
- Decisions are logged in docs/decisions.md through 2026-11-10.
- Still no application code, no tests, and no Playwright browser installed.
- Next: final review of the Milestone 1 spec, Playwright browser install (needs owner
  approval), then observe() with tests.

## 2026-11-24 - fingerprint code, spec decisions, fourth fixture
- Application code: src/typed_browse/browser/fingerprint.py with
  compute_fingerprint(url, controls), and tests/test_fingerprint.py. Nine tests,
  including golden vectors G1, G2 and G3; G3 pins the non-ASCII rule, hashing
  raw UTF-8 characters.
- Merged on main since the last entry: PR #12 (non-ASCII fingerprint hashing),
  PR #13 (unknown element policy), PR #15 (control field values), PR #16 (submit
  and page values), PR #17 (section 8 input edge case tests) and PR #18 (input
  edge cases fixture). Main is at 1bf532f, the merge of PR #18, where pytest
  shows 9 passed and ruff is clean.
- Spec decisions since the last entry, all logged in docs/decisions.md:
  2026-11-18 non-ASCII hashing; 2026-11-20 only mapped elements are indexed and
  unknown is never produced; 2026-11-20 (continued) per-type values for the five
  control fields; 2026-11-21 submit input label, page.text_summary and
  schema_version; 2026-11-22 new tests, the input_edge_cases fixture and the
  case-insensitive type rule.
- Spec section 8 now carries B1 to B11, H1 to H8, D1 to D7, G1 to G3 and I1 to
  I8 in the new section 8.5. Only the G tests exist as code.
- Fixtures: four files in tests/fixtures/, the three earlier ones plus
  input_edge_cases.html.
- Environment: Playwright Chromium is installed outside the repo, and a
  read-only check opened input_edge_cases.html by file URL: the browser treats a
  missing type as text and type SEARCH as search. The venv runs Python 3.14.10.
- Still not built: the snapshot data model, observe(), browser actions,
  stale-page detection, policy checks, the independent verifier, replay mode,
  and any Jev or Groq code.
- Not yet asserted by any test, from section 8.5: page.text_summary for a page
  with no rendered text, and the exclusion of scripts and styles from it.
- Next: the snapshot data model, written test-first from the B7 JSON round-trip,
  then observe().
- Housekeeping still open: pin the Python version; the stale CLAUDE.md status
  paragraph and its Commands: UNKNOWN section; the dev-context doc at the repo
  root; the license choice (D11); payment-field detection before a real-website
  run; the parent docs/snapshot-spec.md not yet matching this spec.

## 2026-11-27 - snapshot data model
- Application code: src/typed_browse/snapshot.py with three pydantic models,
  Page, Control and Snapshot, and tests/test_snapshot.py with 28 test cases,
  including the B7 JSON round trip. Committed in dcc7390 and merged in PR #20.
  It does not import the fingerprint module.
- PR #21 (aef64c0) fixed a ruff import-order error in tests/test_snapshot.py. It
  appeared on main after PR #20 was merged, although earlier runs on the branch
  had passed. Inferred cause: a cached ruff result, plus the model module not
  existing yet when the import block was first written. Verification commands
  now use uv run ruff check . --no-cache.
- PR #22 (1098162) added the 2026-11-27 entry to docs/decisions.md with the nine
  snapshot model decisions.
- Main was at 017a2e8, the merge of PR #22, when this entry was written: pytest
  shows 37 passed and ruff is clean with --no-cache.
- Still not built: observe(), browser actions, stale-page detection, policy
  checks, the independent verifier, replay mode, and any Jev or Groq code.
- Not yet asserted by any test, from section 8.5: page.text_summary for a page
  with no rendered text, and the exclusion of scripts and styles from it.
- Next: observe(), written test-first against the four fixtures.
- Housekeeping still open: pin the Python version and the ruff configuration
  (pyproject.toml); the stale CLAUDE.md status paragraph and its Commands
  section, which should use the --no-cache form; the dev-context doc at the repo
  root; the license choice (D11); payment-field detection before a real-website
  run; the parent docs/snapshot-spec.md not yet matching the milestone spec.

## 2026-11-28 - tooling pins and ruff correction
- Correction to the 2026-11-27 entry on the ruff import-order error. Ruff
  classifies by submodule: typed_browse.<mod> counts as first-party only when
  that module's file exists. A stdin experiment that wrote no file showed that
  while src/typed_browse/snapshot.py did not exist, ruff asked for one merged
  import block; once the file existed, ruff asked for a blank line between the
  third-party and first-party groups. The 2026-11-27 entry said the package,
  not the submodule, did not exist. Still Inferred: a cached ruff result let the
  merged block pass in the run right after snapshot.py was created.
- pyproject.toml now has [tool.ruff.lint.isort] with
  known-first-party = ["typed_browse"], so classification no longer depends on
  which files exist. Trade-off: ruff no longer flags an import of a
  not-yet-written typed_browse submodule, though pytest still fails on it.
  Merged in PR #24 (e45525b).
- .python-version pins 3.14, merged in PR #25 (4cd661e). After adding it, uv
  still selected the venv interpreter, Python 3.14.10, and uv.lock was
  unchanged. That does not show uv reads the file: the venv already satisfied
  the request.
- Line endings: this machine checks files out with CRLF (git autocrlf) while the
  repository stores LF, which git ls-files --eol reports as i/lf and w/crlf.
  Nothing broke, and no .gitattributes is planned.
- The CLAUDE.md status paragraph and Commands section were refreshed in commit
  9fcf344, on branch refresh-claude-md. No PR number applies yet.
- Still stale in CLAUDE.md, unchanged: the Browser and DOM-control
  representation section still calls the snapshot format and DOM-control schema
  UNKNOWN, and the Git and change control section still calls docs/progress.md
  and docs/decisions.md proposed files.
- Still not built: observe(), browser actions, stale-page detection, policy
  checks, the independent verifier, replay mode, and any Jev or Groq code.
- Not yet asserted by any test, from section 8.5: page.text_summary for a page
  with no rendered text, and the exclusion of scripts and styles from it.
- Next: observe(), written test-first against the four fixtures.
- Housekeeping still open: the two stale spots in CLAUDE.md named above; the
  dev-context doc at the repo root; the license choice (D11); payment-field
  detection before a real-website run; the parent docs/snapshot-spec.md not yet
  matching the milestone spec.

## 2026-11-30 - CLAUDE.md refresh and browser smoke test
- PR #26 (refresh-claude-md) refreshed the CLAUDE.md status paragraph and
  Commands section in 9fcf344, alongside the progress log commit ee37778,
  merged in 43aa260. This corrects the 2026-11-28 entry, which said no PR
  number applied yet.
- PR #27 (add-browser-smoke-test) added tests/conftest.py in 4ff9e22 and
  tests/test_browser_smoke.py in 8fd054a, merged in 4733c30. conftest.py has
  one session-scoped headless Chromium, a fresh page per test, and a
  fixture_url helper that maps a fixture name to its file URL. The smoke test
  file has 6 test cases.
- Main was at 4733c30, the merge of PR #27, when the owner verified: pytest 43
  passed, ruff clean with --no-cache (owner-reported terminal output).
- Still stale in CLAUDE.md: the Browser and DOM-control representation section
  still calls the snapshot format UNKNOWN, and the Git and change control
  section still calls docs/progress.md and docs/decisions.md proposed files.
- Next: text normalizer, then observe() in slices.

## 2026-12-01 - text normalizer and observe for basic_page
- PR #28 (add-text-normalizer) added normalize_whitespace in
  src/typed_browse/browser/text.py (cf1ad62) with 11 tests in
  tests/test_text.py (0fa90ce), written test-first, merged in e064da4. It
  collapses whitespace runs including newlines and non-breaking spaces, trims
  the ends, and always returns a string.
- PR #29 (observe-basic-page) added observe(page) in
  src/typed_browse/browser/observe.py (5846036) with 7 tests in
  tests/test_observe.py (9194cf5: B1 to B6 and B11), written test-first
  against basic_page, merged in 6a5e19c. The JavaScript only selects and
  reads; Python applies the spec rules. Disabled handling, hidden elements and
  submit inputs are not implemented yet.
- Main was at 6a5e19c, the merge of PR #29, when this entry was written:
  pytest shows 61 passed and ruff is clean with --no-cache.
- docs/decisions.md gained the 2026-11-30 and 2026-12-01 entries in c6dfed2
  ("Log observe design decisions"), on this branch and not yet merged, so no
  PR number applies to it.
- Working method change, owner decision: the owner now runs every
  state-changing git command (branch, add, commit, push). Claude Code only
  edits the one allowlisted file and runs read-only git commands.
- Still not built: hidden-element filtering, disabled controls, submit inputs,
  the fingerprint asserted through observe(), browser actions, stale-page
  detection, policy checks, the independent verifier, replay mode, and any Jev
  or Groq code.
- Not yet asserted by any test, from section 8.5: page.text_summary for a page
  with no rendered text, and the exclusion of scripts and styles from it.
- Next: observe() slice (c) for hidden_input_case, tests H1 to H8, test-first,
  on its own branch.
- Housekeeping still open: the two stale spots in CLAUDE.md named above; the
  dev-context doc at the repo root; the license choice (D11); payment-field
  detection before a real-website run; the parent docs/snapshot-spec.md not yet
  matching the milestone spec; and 5bcc55a, whose message reads "fix: restore
  .gitignore" while the commit changes only docs/snapshot-spec-milestone1.md.

## 2026-12-03 - hidden, disabled and submit slices
- PR #30 (docs-observe-design) merged the 2026-11-30 and 2026-12-01 entries
  of docs/decisions.md (c6dfed2) and the 2026-11-30 and 2026-12-01 entries of
  docs/progress.md (e7489e3), in 8ce64fb. This corrects the 2026-12-01 entry,
  which said the decisions commit was not yet merged and had no PR number.
- PR #31 (fix-claude-md-stale) refreshed the stale statements in CLAUDE.md in
  e93c0f2, merged in 79b63ca: the status paragraph, the snapshot format
  bullet, the proposed-files note, an owner-runs-git rule and the test count.
- PR #32 (observe-hidden-input): tests H1 to H8 for hidden_input_case in
  e119fcc, then an observe() change in f816009 that drops elements whose
  computed display is none or whose computed visibility is hidden; merged in
  444f960.
- PR #33 (observe-disabled-submit): tests D1 to D4 and D7 for
  disabled_submit_page in 202e025, then an observe() change in 652dde1 that
  reads each element's disabled property and derives disabled, actionable and
  text_input_allowed; merged in fc824f3.
- PR #34 (observe-input-edge): tests I1 to I7 for input_edge_cases in 66ef5af,
  then an observe() change in 083da18 that indexes submit inputs as buttons
  labelled by their value; merged in 811ca84.
- In each of the three observe slices the tests were committed first and
  failed for the predicted reasons before the implementation was added:
  3 failed in the hidden slice (H1, H4, H5), 2 in the disabled slice (D2, D3)
  and 6 in the input edge slice (I1 to I6). Owner-reported terminal output.
- Main was at 811ca84, the merge of PR #34, when this entry was written:
  pytest shows 81 passed and ruff is clean with --no-cache.
- docs/decisions.md gained the 2026-12-03 entry in 19d1489, on this branch and
  not yet merged, so no PR number applies to it.
- Still stale after this entry: CLAUDE.md still says main is at 8ce64fb with
  61 passing, and its not-built list still names hidden-element filtering,
  disabled controls and submit inputs. A CLAUDE.md refresh is the next step on
  this branch.
- Still not built: the fingerprint asserted through observe() (B8 to B10, D5,
  D6 and I8), browser actions, stale-page detection, policy checks, the
  independent verifier, replay mode, and any Jev or Groq code.
- Not yet asserted by any test, from section 8.5: page.text_summary for a page
  with no rendered text, and the exclusion of scripts and styles from it. Also
  unpinned and not handled in observe(): elements inside a hidden ancestor,
  zero-size elements, controls inside a disabled fieldset, aria-disabled, and
  input types button, reset and image. See the 2026-12-03 entry in
  docs/decisions.md.
- Next: refresh CLAUDE.md, then the fingerprint slice, written test-first.
- Housekeeping still open: the dev-context doc at the repo root; the license
  choice (D11); payment-field detection before a real-website run; the parent
  docs/snapshot-spec.md not yet matching the milestone spec; 5bcc55a, whose
  message reads "fix: restore .gitignore" while it changes only
  docs/snapshot-spec-milestone1.md; and 4ff9e22, whose message reads "Add
  browser fixtures" while it adds only tests/conftest.py.

## 2026-12-05 - fingerprint through observe and actions decisions
- Corrections to the 2026-12-03 entry. That entry said the decisions commit
  was not yet merged and had no PR number, and that CLAUDE.md still reported
  main at 8ce64fb with 61 passing. PR #35 (docs-observe-slices) merged
  19d1489, the 2026-12-03 decisions entry, 8beb086, the progress entry, and
  da7cc36, the CLAUDE.md refresh, in b6c56fa, changing CLAUDE.md,
  docs/decisions.md and docs/progress.md. The CLAUDE.md refresh in that PR
  carries main at 811ca84 with 81 passing.
- PR #36 (observe-fingerprint) added B8, B9 and B10, D5, D6 and I8 to
  tests/test_observe.py in c0181e1, merged in 07b0812; no application code
  changed. Counting the file gives 33 tests there: 10 B, 8 H, 7 D and 8 I;
  B7 sits in tests/test_snapshot.py and G1 to G3 in tests/test_fingerprint.py.
  Owner-reported terminal output: 87 passed, and ruff check . --no-cache
  clean.
- The fingerprint tests recompute the expected hash themselves and never call
  compute_fingerprint, so a bug shared with the implementation cannot pass
  silently. A mutation check was run against that design; it is recorded in
  the 2026-12-05 entry of docs/decisions.md, where the outcome is labelled
  Inferred, and its details are not repeated here.
- Spec coverage: every case in the milestone spec is now asserted, B1 to B11,
  H1 to H8, D1 to D7, G1 to G3 and I1 to I8, counted across
  tests/test_observe.py, tests/test_snapshot.py and tests/test_fingerprint.py.
- docs/decisions.md gained the 2026-12-05 entry in 0f0f9ea, the first commit
  of branch docs-catch-up, local and not merged, so no PR number applies to
  it. It records the fingerprint slice and the browser-actions design
  decisions, which are Proposed design, decided by the owner, and not yet in
  a spec.
- Still stale: CLAUDE.md says main is at 811ca84 with 81 passing, and its
  not-built list still names the fingerprint through observe(). A CLAUDE.md
  refresh is the next step on this branch.
- Still not built: browser actions, stale-page detection, policy checks, the
  independent verifier, replay mode, a fake Jev, and any Jev or Groq code.
- Not yet asserted by any test: page.text_summary for a page with no rendered
  text, and the exclusion of scripts and styles from it. Also unpinned in
  observe(), per the 2026-12-03 decisions entry: elements inside a hidden
  ancestor, zero-size elements, controls inside a disabled fieldset,
  aria-disabled, input types button, reset and image, and a whitespace-only
  submit value. A hidden-ancestor fixture is recommended before any
  real-website run.
- Next: refresh CLAUDE.md, then write docs/actions-spec.md. That spec must
  name the shared selection function decision 3 needs, because observe.py
  inlines its selector and hidden filter today.
- Housekeeping still open: the dev-context doc at the repo root; the license
  choice (D11); payment-field detection before a real-website run; the parent
  docs/snapshot-spec.md out of date; 5bcc55a, whose message reads "fix:
  restore .gitignore" while it changes only docs/snapshot-spec-milestone1.md;
  and 4ff9e22, whose message reads "Add browser fixtures" while it adds only
  tests/conftest.py. Both were re-checked in git for this entry.

## 2026-12-06 - actions spec and owner decisions
- docs/actions-spec.md is on main with sections 1 to 12 and 710 lines. PR #43
  (merge d13f37c, "Add deferred items to actions spec") added the deferred
  items, and PR #44 (merge 8b941a8, commit 7919403 "Record owner decisions in
  actions spec") recorded the 2026-12-06 owner decisions. The decisions
  themselves are not repeated here; see docs/actions-spec.md and the
  2026-12-06 entry of docs/decisions.md.
- docs/decisions.md gained that 2026-12-06 entry in 33c0fc7, on branch
  log-actions-decisions. The branch was local and not yet pushed when this
  entry was written, so no PR number applies to it.
- Application code is unchanged since 07b0812. Before PR #44 the owner's
  terminal showed 87 tests passing and ruff check . --no-cache clean; this
  work changed documentation only.
- The Measured paragraphs in sections 4 to 8 of the spec come from a
  Playwright probe run on local file pages, with Playwright 1.63.0, Chromium
  153.0.8010.12 and Python 3.14.10. The probe files are outside the
  repository in E:/typedbrowse-probe/ and were never committed; run 2 is the
  one that counts.
- Still not built: browser actions (actions.py does not exist), the
  read_controls refactor, the observe() read-only change, stale-page
  detection in a loop, policy checks, the independent verifier, replay mode,
  a fake Jev, and any Jev or Groq code.
- Still Proposed in the spec: the line that the executor enforces no length
  cap, and the failing-fresh-read sub-case. Unknown: how observe() itself
  fails.
- Loop design: fill and set_checked never change the fingerprint, which is
  Measured; how page change is measured is defined nowhere.
- observe() gaps: a hidden ancestor needs a fix and a fixture before any
  real-website run. Zero-size elements, controls in a disabled fieldset,
  aria-disabled, input types button, reset and image, a whitespace-only
  submit value and payment-field detection stay unpinned.
- Probe gaps, Unknown: whether a timed-out click can ever take effect, how
  is_checked behaves, what uncheck does on a prevented box that starts
  checked, and whether the offline route fires for file: URLs.
- Unverified: whether tests/fixtures/basic_page.html holds a fragment link, a
  checkbox labelled Subscribe and a text input, which cases A1, B5, C1 and D3
  assume.
- Next: the CLAUDE.md refresh on this branch; then, each on its own branch
  and test first, the read_controls refactor, the observe() read-only change,
  and slices (a) to (e). Live Jev and Groq come last.
- Housekeeping: the parent docs/snapshot-spec.md is out of date; the
  dev-context doc sits at the repo root; the license choice (D11) is open;
  5bcc55a and 4ff9e22 have wrong messages; origin/actions-spec-3 holds
  356afd9 with a wrong message and never gets a PR; merged branches can be
  deleted only with the owner's approval.

## 2026-12-07 - read_controls refactor
- PR #47 (merge 3cccd6a, feature commit cb4ca1d, test commit 1a4d137) added
  read_controls(page) to src/typed_browse/browser/observe.py. It returns the
  Snapshot and a list of live ElementHandle objects, one per kept control.
  observe() is now a thin caller that disposes the handles and returns only
  the Snapshot.
- tests/test_read_controls.py was committed first. It pins that handle N is
  the live node of control N.
- Behaviour is unchanged: the dumps of observe() and of
  read_controls(page)[0] on all four fixtures hashed identical to the dump
  taken before the change.
- At 3cccd6a the owner's terminal showed 88 tests passing (87 before) and
  ruff check . --no-cache clean.
- Not measured: the cost of the extra round trips per kept control, and how
  handles behave after navigation, for a hidden ancestor and for a covered
  control. Known small leak: if as_element() returns None, the intermediate
  handle is not disposed before the RuntimeError.
- Still not built: browser actions (actions.py does not exist), the
  observe() read-only change, stale-page detection in a loop, policy checks,
  the independent verifier, replay mode, a fake Jev, and any Jev or Groq code.
- Next: merge the documentation branch, then the observe() read-only change
  on its own branch, test first.

## 2026-12-08 - read-only text input
- Branch readonly-input, from main at 24cc9b5. Not pushed and not merged when
  this entry was written, so no PR number and no merge hash applies. Four
  commits: 35ab608 adds tests/fixtures/readonly_input_page.html, four text
  inputs with Notes editable and Account ID, Reference and Find read-only;
  20c9492 adds the test in tests/test_observe.py, 40 insertions and 1
  deletion, its staged diff reviewed hunk by hunk; 8269090 changes
  src/typed_browse/browser/observe.py, 3 insertions and 1 deletion, adding a
  read_only field to the page script, a read_only local and "and not
  read_only" in the text_input_allowed expression, with Control and the
  fingerprint code unchanged; 7759137 changes
  docs/snapshot-spec-milestone1.md, 2 insertions and 1 deletion, in section 2.
- Spec change, section 2 of the milestone spec: a new bullet after the
  disabled bullet says a read-only text_input has text_input_allowed false
  while actionable stays true, and the text_input row of the per-type table
  now reads "true for an editable input, false for a read-only one". The
  disabled bullet, and the bullet saying actionable depends only on disabled,
  are unchanged.
- Test strategy: the test came first, 20c9492 before 8269090.
- Measured before 8269090, owner-reported terminal output: 89 tests pass, 88
  before the change, ruff check . --no-cache clean, and the file's line
  endings intact. The dumps of observe() and of read_controls on the four old
  fixtures are identical to the baseline dump taken before the change.
- Open: the fingerprint rule covers disabled only, so a field that becomes
  read-only does not change the fingerprint; that belongs to the loop design.
  Section 8 of the milestone spec has no read-only case, so R1 is pinned in
  the test file only. The plan for the fix predicted "3 insertions, 0
  deletions" and the measured stat was 3 and 1, so plan stats are not trusted.
  docs/actions-spec.md lines 379 to 389 become false when this branch merges,
  which a later docs pass owns.
- README.md line 8 still says no agent, provider or browser logic exists,
  which the observe() work makes stale. Inferred, from reading the file.
- Still not built: browser actions (actions.py does not exist), stale-page
  detection in a loop, policy checks, the independent verifier, replay mode,
  a fake Jev, and any Jev or Groq code. The observe() read-only change is now
  built.
- Next: the decisions.md entry, then the CLAUDE.md refresh for 88 to 89 and
  the stale 3cccd6a status line, each as its own commit; then push, a PR and a
  merge commit; then slices (a) to (e).

## 2026-12-08 (continued)
- PR #49 is merged at 3658c17, and local main equals origin/main. Branch
  readonly-docs-fix carries four documentation commits on top of it: 7cc6e1c
  "Update actions spec for read-only input change" (29 insertions, 19 deletions;
  742 lines, CRLF, no bare LF, no non-ASCII, no line over 80 columns); aaa163d
  "Update README status" (3 insertions, 1 deletion; README stays LF); 7053842
  "Update CLAUDE.md status" (4 insertions, 7 deletions; 196 lines, CRLF); and
  9106abc "Fix label dates in actions spec" (23 insertions, 22 deletions; 743
  lines, CRLF, no bare LF, no non-ASCII, no line over 80 columns).
- Corrections to the 2026-12-08 entry. Its Next line was carried out in 28ce9ff
  and 3f45b5b, and PR #49 is merged. Lines 379 to 389 of docs/actions-spec.md,
  which that entry said a later docs pass owns, are fixed on this branch by
  7cc6e1c and 9106abc and are not yet on main. 9106abc moved the 2026-12-08
  facts out from under older Owner decision labels and put them under Read from
  the code (2026-12-08).
- Plan numbers are not trusted. The plan for 7cc6e1c predicted 31 insertions and
  21 deletions, and the measured stat was 29 and 19. The labels plan gave line
  deltas that were wrong in three places and a total that did not match the
  final text. The tests and ruff are verified at 3f45b5b, not at 3658c17.
- Still open: origin/readonly-input is merged, and deleting it needs owner
  approval (Unknown); origin/actions-spec-3 never gets a PR; README line 3
  describes the verifier in the present tense although no verifier exists.
- Next: the decisions.md (continued) entry, which also corrects "No PR yet" in
  the 2026-12-08 entry; then push this branch, one PR with a merge commit, then
  slices (a) to (e).

## 2026-12-10 - slice (a), click action
- Slice (a), click effects, is built and merged. Verified by the owner's
  terminal, per STATUS: PR #51 merged at 934ebf0 as a Create a merge commit,
  parents 7baabf9 and 19e6b7a; commits 0778aa0 "Add click fixture"
  (tests/fixtures/click_effects_page.html, four controls: Probe submit,
  Covered button, Hidden ancestor button, Removable button), 934220f "Add
  click tests" (tests/test_actions.py, cases A1 to A6; A5 and A6 call the
  private _click_handle on a held handle; TEST_TIMEOUT_MS = 1_000) and
  19e6b7a "Add click action" (src/typed_browse/actions.py: strict pydantic
  ActionResult, DEFAULT_ACTION_TIMEOUT_MS = 10_000, click, _click_handle);
  3 files, 211 insertions, 0 deletions; 95 tests pass and ruff check .
  --no-cache is clean at 934ebf0; Playwright 1.63.0, Chromium 153.0.8010.12,
  Python 3.14.10. Inferred: 95 is the 89 tests of the read-only work plus the
  six new cases.
- Order of work: tests first, then the implementation, one commit per file.
  The ACT-6 plan was rejected by the owner; the reasons are in
  docs/decisions.md 2026-12-10 and this entry does not repeat them.
- Corrections to the 2026-12-08 (continued) entry, stated as corrections.
  That entry says the fixes of commits 7cc6e1c and 9106abc are "not yet on
  main", that origin/readonly-input still needs an approval to delete, and
  that its Next line is to push the branch and open a PR. Verified by the
  owner's terminal, per STATUS: PR #50 is merged, and readonly-docs-fix,
  readonly-input (local and remote) and origin/actions-spec-3 are deleted.
  Verified by the owner's terminal: the PR #50 merge commit is 7baabf9, with
  the subject "Merge pull request #50 from kachray/readonly-docs-fix".
- Documentation pass in progress on branch click-docs from 934ebf0:
  docs/actions-spec.md and docs/decisions.md are edited and not committed;
  docs/progress.md (this entry), CLAUDE.md and README.md are still to do. No
  commit hash is named here, because git log shows none for this branch.
- Measured facts and hazards are recorded in docs/actions-spec.md section 9
  (Playwright 1.63.0, Chromium 153.0.8010.12, Python 3.14.10, local file
  pages). This entry points to them and does not copy them.
- Still not built (Verified per STATUS): act, set_checked, fill, the stale
  check, bad_index, the type and disabled checks, policy, the verifier,
  replay, a fake Jev, any Jev or Groq code.
- Open: click-action (local and origin) is merged and deleting it needs owner
  approval (Unknown, not answered); README line 3 still describes the verifier
  in the present tense although no verifier exists (Inferred); the open items
  of the earlier entries that this entry does not mention carry unchanged.
- Next: CLAUDE.md status (keep it at or under 200 lines), then README.md
  status, then stage one commit per file, one PR, merge with Create a merge
  commit; then slices (b) checkbox rules, (c) fill, (d) stale page, (e) not
  actionable, each on its own branch and fixture, tests first. The
  hidden-ancestor fix and fixture are a hard prerequisite before any
  real-website run.

## 2026-12-18 - slice (b), checkbox rules
- Slice (b), checkbox rules, is built and merged. Verified by the owner's
  terminal, per STATUS: PR #53 merged at 1729a1f as a Create a merge commit,
  parents 2b7160a and 8fdc548; commits 1b5f702 "Add checkbox fixture",
  0ad3668 "Add checkbox tests", a3f78b9 "Add set_checked action" and 8fdc548
  "Fix set_checked docstring"; 100 tests pass and ruff check . --no-cache is
  clean on main at 1729a1f.
- B5, click on a checkbox, moved from slice (b) to slice (e), Owner decision
  (2026-12-14), because the case needs the type check that slice (e) adds.
  Recorded in docs/actions-spec.md section 11, under slice (e), and in
  docs/decisions.md 2026-12-17.
- B4, the prevented checkbox, gets _NOT_TAKEN_REASON, the string "the change
  was attempted and did not take", from two paths: the message-match path,
  where a Playwright error contains the text "did not change its state", and
  the end-state guard path, where the end-state re-read still differs after
  handle.set_checked returned without raising. Read from the code
  (2026-12-16). Which path B4 takes in a test run, and whether any test
  reaches the end-state guard, is Unknown (2026-12-16).
- Correction to the 2026-12-10 entry, stated as a correction. Lines 428 to
  431 say the click-docs pass is not committed and "No commit hash is named
  here, because git log shows none for this branch." Out of date: PR #52
  merged at 2b7160a on 2026-12-11, parents 934ebf0 and 45a3848, with commits
  5f31137, a710478, c59379c, 942d628 and 45a3848.
  Verified by the owner's terminal (git log).

## 2026-12-18 - slice (c), fill
- Slice (c), fill, is built and not merged. Verified by the owner's terminal:
  on branch fill-action over 9695ef5, the commits are 09ae545 "Add fill
  tests", caa7698 "Add fill action", dae66c6 "Record fill in actions spec",
  da1cfc2 "Update CLAUDE.md for fill" and f229702 "Update README for fill";
  103 tests pass and ruff check . --no-cache is clean on the code of caa7698;
  nothing is pushed.
- fill and its private helper _fill_handle are in
  src/typed_browse/actions.py, scoped to what set_checked does today:
  input validation, a fresh read_controls, and string-keyed error
  mapping. A missing or non-string text returns error before the page is
  read. Every reason is a fixed string literal, so the reason never
  contains the text. fill does not read the value back, a deliberate
  choice recorded in docs/actions-spec.md section 8. The reason for
  non-string text, "a text value is required", is current behaviour, not
  an owner decision. Read from the code (2026-12-18)
- tests/test_fill.py holds C1, C2 and C5 only. C1 fills the City field of
  basic_page.html with "Porto" and asserts status done, that the field
  reads "Porto", and that "Porto" is not in the reason. C2 fills the same
  field with an empty string and asserts status done and that the field
  reads empty. C5 omits the text, so the default None, and asserts status
  error and that the field still reads "Lisbon". C5 asserts neither the
  reason text nor a call count. Read from the code (2026-12-18)
- Moved by Owner decision (2026-12-18): C3 and C4 to slice (e), because
  both need the not_actionable checks that slice (e) adds; C6 and the
  click half of C8 to the slice that builds act, because click takes no
  text parameter. C7 is not moved and not built; its slice is pending an
  owner decision. Unknown (2026-12-18)
- Documentation updated so far for this slice: docs/actions-spec.md (dae66c6),
  CLAUDE.md (da1cfc2) and README.md (f229702). Verified by the owner's
  terminal
- Not covered, and stated as unmeasured: fill on a detached node, where
  the stale branch copies the click message check on the assumption
  that the same Playwright message applies; fill on a non-text control;
  and the executor's outcome on a read-only input. C1 is the only test that
  asserts a reason lacks the text, and it does so on the done path.
  Unknown (2026-12-18)
- Still not built: act, stale-page detection, the stale, bad_index, type
  and disabled checks, policy, the verifier, replay, a fake Jev, any Jev or
  Groq code.
- Next: slices (d) stale page and (e) not actionable, as in STATUS. The
  hidden-ancestor fix and fixture are a hard prerequisite before any
  real-website run.
- The open items of the earlier entries that this entry does not mention
  carry unchanged.
- Correction (2026-12-18) to the slice (c) entry above, stated as a
  correction. Five statements in it are out of date. Line 475, "built and
  not merged": the code is merged as PR #55 at 2c53eb2, a merge commit with
  parents 9695ef5 and d5e2148. Lines 476-478, which list the code commits
  under fill-action: the code commits 09ae545, caa7698 and d5e2148 are on
  fill-code, merged and pushed, not deleted (deleting it needs owner
  approval), and fill-action holds docs commits only. Lines 479-480, "103
  tests pass" and "nothing is pushed": 103 was true of the code of caa7698
  alone; 104 tests pass and ruff check . --no-cache is clean on main at
  2c53eb2. Line 490, "C1, C2 and C5 only": tests/test_fill.py also holds
  C7. Line 500, "C7 is not moved and not built": C7 is built as a tests-only
  step, test_c7_bool_text_is_an_error, which asserts status error and that
  the field still reads "Lisbon", and asserts no reason text. Verified by
  the owner's terminal, per STATUS.

## 2026-12-19 - slice (d), stale page
- Slice (d), the stale page check, is built and merged. Verified by the
  owner's terminal: PR #57 merged to main as 975c3a5, a merge commit, with
  a6f5f06 "Add stale check to click, fill and set_checked" and 1cff575
  beneath it; 108 tests pass on main. ruff check . --no-cache was clean on
  stale-code before the commit and was not re-run on main. The commit
  changed src/typed_browse/actions.py and added tests/test_stale.py: 162
  insertions, 20 deletions.
- _stale_result(fresh_fingerprint, fingerprint) returns a stale ActionResult
  when the two differ, else None. click, set_checked and fill each call it
  with fresh.fingerprint and the fingerprint argument, inside the existing
  try, after the fresh read and before handles[index] is used. The try has
  only a finally that disposes the handles, so a stale return still releases
  them. The stale reason is the literal "the page changed since it was
  observed" (_STALE_REASON); it is current behaviour, not an owner decision.
  Read from the code (2026-12-19)
- tests/test_stale.py holds D1-D4. D1 disables #city after observe, so the
  fingerprint changes, and checks that click, fill and set_checked each
  return stale with nothing acted on and "not attached" absent from the
  reason. D4 does the same with an out-of-range index on click only. D2 and
  D3 are negatives (a repeat fill, a repeat check); they would also pass on
  the code before PR #57, so they pin the fingerprint's blind spots, not the
  compare. Read from the code (2026-12-19)
- Not covered, stated as unmeasured, Unknown (2026-12-19): a failing fresh
  read, where read_controls sits above the try and still propagates
  uncaught, with no test; a detached node with the fingerprint held, with no
  D test; fill on a detached node; stale before bad_index for fill and
  set_checked; and handle disposal on a stale return. The detached-node
  stale branch in all three handlers returns "the element is not attached",
  not _STALE_REASON. Read from the code (2026-12-19)
- Correction (2026-12-19) to the slice (c) entry, stated as a correction.
  Its "Still not built" line lists stale-page detection and the stale
  status. Both are now built for click, set_checked and fill. The rest of
  that line stands. README.md line 13 has the same error, "Not built: act,
  stale-page detection, policy checks", and says 104 tests, Verified by the
  owner's terminal; README.md is not edited here.
- Process: the applies of the docs/decisions.md entry and of this entry
  both landed before their plans were reviewed. That makes seven early
  applies, counting the five in STATUS; the cause is Unknown. Claude Code's
  report of the first said test_stale.py and actions.py were still
  modified. The owner's terminal showed an empty tree, Verified by the
  owner's terminal, so the report was wrong; the report itself is Inferred.
- Carried: docs/decisions.md lines 4 and 10 hold non-ASCII bytes that
  predate this work, Verified by the owner's terminal; deleting fill-code,
  fill-action and stale-code needs owner approval, not given.
- Correction (2026-12-19) to the docs/decisions.md entry of the same date,
  stated as a correction. Its Source of record names the STATUS for PR #57
  and the 108 count. The STATUS of 2026-12-19 predates PR #57 and gives 108
  only as an expected figure; both facts are Verified by the owner's
  terminal. Its items 2 and 3 label facts read from doc files as Read from
  the code; they are Read from the file.
- Next: the spec-cleanup PR for the state lines named in the 2026-12-19
  decisions entry; slice (e), plan first; the hidden-ancestor fix before any
  real-website run.
- Source of record: git log for PR #57, 975c3a5, a6f5f06 and 1cff575; the
  owner's terminal for the 108 tests on main and the clean ruff run on
  stale-code; src/typed_browse/actions.py and tests/test_stale.py for the
  code and test reads.
- Status: written on branch stale-docs, not pushed, not merged.

## 2026-12-19 - docs PRs #58 to #61, state lines removed
- Four docs PRs are merged to main, each a merge commit. Verified by the
  owner's terminal, from git log after each pull. PR #58, e682100: the
  stale-docs commits a65e6a9 and 92ddf8b, changing docs/decisions.md and
  docs/progress.md. PR #59, 176508c: spec-cleanup, commits 062da05 and
  c3507aa, changing docs/actions-spec.md only. PR #60, 016d6b3:
  claude-md-state, commits c21c163 and 161860c, changing CLAUDE.md only.
  PR #61, 41e82a4: readme-status, commit 019a9b9, changing README.md only.
- main is 41e82a4, equal to origin/main. 108 tests pass and ruff check .
  --no-cache is clean on main, both run after the PR #61 pull. Verified by
  the owner's terminal.
- docs/actions-spec.md went from 958 to 908 lines. PR #59 removed the state
  lines named in the 2026-12-19 decisions entry, the two paragraphs that
  stated the module was empty or that only the snapshot code existed, and
  the superseded Pointer paragraphs, and added a paragraph to section 9
  naming both stale reasons. The reason "the page changed since it was
  observed" is _STALE_REASON at src/typed_browse/actions.py line 31,
  returned at line 40, for a fingerprint that differs. The reason "the
  element is not attached" is returned at lines 75, 128 and 175, one per
  action, behind the match on "Element is not attached to the DOM", for a
  detached node. Verified by the owner's terminal (Select-String).
- CLAUDE.md went from 199 to 174 lines. PR #60 removed the state block
  (status date, code layout, test list, "104 passing", "Not built") and the
  "(100 pass, verified at 1729a1f)" parenthetical, and added a pointer: state
  lives in docs/progress.md and STATUS. README.md went from 30 to 27 lines.
  PR #61 replaced its Status text, including "104 tests pass" and "Not
  built: ... stale-page detection ...", with a pointer to docs/progress.md.
- Corrections (2026-12-19) to the slice (d) entry above, stated as
  corrections. Four statements in it are out of date. "was not re-run on
  main": ruff check . --no-cache is clean on main, Verified. "Status:
  written on branch stale-docs, not pushed, not merged": it is merged as PR
  #58. "Next: the spec-cleanup PR": done, PR #59. "README.md is not edited
  here": README.md is edited by PR #61. The Unknown list in that entry
  stands.
- Process: six more applies landed before their plans were reviewed, thirteen
  in all counting the seven above, each after a prompt marked plan only: two
  on docs/actions-spec.md, two on CLAUDE.md, one on README.md, and one
  on docs/progress.md. The cause is Unknown. Separately, commit 062da05
  was made on local main instead of a branch, because the branch had not been
  created. Nothing was pushed; it was moved with git switch -c spec-cleanup
  and git branch -f main origin/main. Verified by the owner's terminal.
- Carried: fill-code, fill-action, stale-code, stale-docs, spec-cleanup,
  claude-md-state and readme-status are merged and pushed, none deleted;
  deleting needs owner approval, not given. docs/actions-spec.md lines 3-7
  and 19-22 name only slices (a) to (c) and omit slice (d). Whether
  `uv run pytest -q` in CLAUDE.md works is Unknown; STATUS says tests run
  from .venv. The README omits the browser install; the command is Unknown.
- Next: slice (e), plan first, once the owner lifts the coding stop; the
  hidden-ancestor fix before any real-website run.
- Source of record: git log from the owner's terminal after each pull; the
  owner's terminal for the 108 tests and the ruff run on main;
  src/typed_browse/actions.py for the reason strings.

## 2026-12-19 - slice (e), not actionable and bad_index
- Slice (e), the not_actionable checks, is built and merged. Verified by the
  owner's terminal: PR #63 merged to main as f991591, a merge commit with
  parents 132c11f and 803f5b6; commits 1eb9df4 "Add not actionable tests"
  (tests/test_not_actionable.py, 354 lines, 19 tests, written test first) and
  803f5b6 "Add not actionable checks" (src/typed_browse/actions.py, 64
  insertions, 13 deletions). On main, 127 tests pass and ruff check .
  --no-cache is clean, both run after the pull.
- Tests first: 16 of the 19 tests failed on arrival for the predicted
  reasons, IndexError for an index at the control count and a wrong status
  otherwise. The three stale-order tests passed on arrival: stale before
  bad_index for fill and set_checked, and stale before type for click. They
  pin an order the code already had. Covered: B5, C3, C4, E1, E2, E3, a
  negative-index case, wrong-type cases for set_checked and click, and
  pairwise order cases. The owner decisions are in the 2026-12-19
  (continued) entry of docs/decisions.md and are not repeated here.
- Process: the tests file was written by an apply that landed before its
  plan was reviewed, and the two extra tests were added the same way. That
  makes two more early applies; the count is now 15 or 16, against 13 or 14
  before, and which number is right is Unknown. The cause is Unknown. The
  applies to src/typed_browse/actions.py and to docs/decisions.md came as
  separate messages after review, as the gate requires.
- Branches: fill-code, fill-action, stale-code, stale-docs, spec-cleanup,
  claude-md-state, readme-status and progress-entry were deleted locally and
  on origin with the owner's approval. not-actionable is merged and not
  deleted; deleting it needs the owner's approval.
- Corrections to earlier entries, stated as corrections. The Carried line
  of the previous entry says the seven branches are merged and none
  deleted; they are deleted now, eight with progress-entry. Its "Next:
  slice (e), plan first" is done. The IndexError and negative-index hazards
  of the click entry are fixed by the code in PR #63.
- Not covered, stated as unmeasured, Unknown: a failing fresh read, which
  still propagates uncaught; a detached node with the fingerprint held;
  fill on a detached node; and handle disposal on a stale or refused return.
  fill on a non-text control is now covered by the wrong-type test, so it is
  no longer unmeasured.
- Still not built: act (C6 and the click half of C8), policy, the verifier,
  replay, a fake Jev, and any Jev or Groq code. The hidden-ancestor fix
  remains required before any real-website run.
- Next: the docs/actions-spec.md update on this branch, then the
  hidden-ancestor fix and fixture, then act.
- Source of record: git log for the PR #63 merge commit and its parents;
  the owner's terminal for the 127 count, the clean ruff run on main and the
  branch deletions.
- Status: written on branch slice-e-docs, not pushed, not merged.

## 2026-12-20 - detached-node tests, fresh-read guard, hidden ancestors, docs

- PR #65, commit 55cf9ed "Add detached node tests". Two detached-node tests
  were added to tests/test_not_actionable.py. 129 tests pass (127 + 2).
  The hash and the test count are per the owner's STATUS; the file detail is
  **Inferred** from git show.
- Probe, Playwright 1.63.0, Chromium 153.0.8010.12, deleted and not
  committed: `checkVisibility()` is false for display:none grandparents,
  hidden ancestors, closed details and content-visibility:hidden. With
  `visibilityProperty: true` it is also false for a visibility:hidden
  ancestor and true for a child that sets visibility:visible. Zero-size
  boxes and opacity:0 stay indexed by decision; checkOpacity and
  contentVisibilityAuto are not used. **Inferred** from docs/decisions.md.
- PR #66, commit b376075 "Guard the fresh read". `click`, `set_checked` and
  `fill` catch only PlaywrightError around the fresh read and return `error`
  with `_READ_FAILED_REASON`, "the page could not be read"; any other
  exception propagates. New file tests/test_fresh_read_failure.py, 4 tests.
  133 tests pass (129 + 4). The hash and the test count are per the owner's
  STATUS; the code detail is **Inferred** from git show.
- Audit of the negative-index guard, no code change: `_bad_index_result`
  checks `0 <= index < control_count` explicitly, and all three actions call
  it before any list access. **Inferred** from reading
  src/typed_browse/actions.py.
- PR #68, commit 6ae40db "Skip controls with hidden ancestors", merge 6104ec0
  with parents 18e863f and 6ae40db. `observe()` indexes a control only when
  `checkVisibility({visibilityProperty: true})` is true; no fallback. New
  fixture tests/fixtures/hidden_ancestor_page.html and new file
  tests/test_hidden_ancestor.py. The hidden-ancestor test in
  tests/test_actions.py was retired and replaced by one in
  tests/test_observe.py. 142 tests pass (127 + 2 + 4 + 10 - 1 = 142).
  **Verified** for the merge 6104ec0 from the owner's terminal; the commit
  6ae40db, the parents and the test count are per the owner's STATUS; the
  code detail is **Inferred** from git show.
- PR #67 is not in this history. Its content is not known and is not described
  here. No merge commit for #67 appears among the twelve most recent merges on
  main (#56 to #68), so it was not merged by a merge commit in that range.
  **Verified** for the merge list from the owner's terminal; what #67 was is
  **Unknown**.
- Correction to the entry before this one, stated as a correction and not a
  rewrite. That entry ends "Status: written on branch slice-e-docs, not
  pushed, not merged." That is out of date: slice-e-docs was merged as PR #64,
  merge commit b8a186d, and the branch is gone locally and on origin.
  **Verified** from the owner's terminal (git log --oneline --merges and
  git branch -a).
- Branches: only `main` remained before this docs branch was cut, per the
  owner's STATUS.
- Docs on branch `docs-visibility-and-guards`, not pushed, not merged:
  d169589 "Record visibility and read guard decisions" changes
  docs/decisions.md; e797691 "Update the actions spec for visibility and read
  guards" changes docs/actions-spec.md. **Verified** for the hashes from the
  owner's terminal; the file lists are **Inferred** from git show.
- Open items:
  - `set_checked` on a node detached by reload returns `error`, not `stale`:
    `is_checked` on a held handle raises Playwright Error "Execution context
    was destroyed, most likely because of a navigation", `_set_checked_handle`
    does not match it, and the fallback returns the inline literal "the
    change failed". No code change. **Inferred** from docs/decisions.md.
  - A read timeout versus a navigation race: a TimeoutError from the fresh
    read is caught as PlaywrightError and returns `error`. Whether that case
    should be `stale` is a loop-layer question to settle in
    docs/actions-spec.md before `act`. **Inferred** from docs/decisions.md.
  - Unmeasured: handle disposal on a failed read, stale or refused return; a
    non-integer index; other real read failures such as a crashed page.
    **Inferred** from docs/decisions.md.
  - observe() gaps: the fingerprint covers disabled only; fieldset and
    aria-disabled are not detected; zero-size boxes and opacity:0 have no
    fixture or test. **Inferred** from docs/decisions.md.
  - Three test files were written with LF and Git warns it will convert them
    to CRLF: tests/test_fresh_read_failure.py,
    tests/fixtures/hidden_ancestor_page.html and
    tests/test_hidden_ancestor.py. Decision pending: normalize them or
    accept LF in tests. **Inferred** from docs/decisions.md.
- Still not built: `act`, policy, verifier, replay, fake Jev, any Jev or
  Groq code. **Inferred** from the earlier entry.
- Next: the remaining docs commits are docs/progress.md (this entry), then
  CLAUDE.md and README.md. Code work (`act`) is not started.
- Source of record: the owner's STATUS and terminal, docs/decisions.md and
  git log.
- Status: written on branch docs-visibility-and-guards, not pushed, not
  merged.

## 2026-12-20 - read timeout, act, docs

- PR #70, merge c4a6a14, commits 043910d "Settle the read timeout mapping"
  and 4504c33 "Record the read timeout decision": docs/actions-spec.md and
  docs/decisions.md only. A read timeout from the fresh read, including one
  from a navigation race, maps to `error` with `_READ_FAILED_REASON`; owner
  decision (2026-12-20); no code change. **Verified** for the merge and
  commit hashes from the owner's terminal.
- PR #71, merge 4d4cf79, commit d34fe46 "Add the act dispatcher":
  `act(page, fingerprint, index, kind, text=None, wanted=None,
  timeout_ms=DEFAULT_ACTION_TIMEOUT_MS)` in src/typed_browse/actions.py, and
  a new tests/test_act.py with 9 tests. Four argument checks run before any
  page read, then it delegates unchanged to click, set_checked or fill. It
  never retries and never returns `blocked`. 151 tests pass (142 + 9).
  **Verified** from the owner's terminal: the merge, the commit, 151 passed
  and ruff clean. The reason wordings and `kind: str` are **Proposed**, not
  owner decisions.
- Docs on branch `document-act`, not pushed, not merged: 1071f82 "Update the
  actions spec for act" and 6ef0af2 "Correct stale act statements in the
  spec", both docs/actions-spec.md only.
- Open items: no test supplies only `wanted` to a click; no test checks
  stale, not_actionable or bad_index through `act`; the act-never-blocked
  test covers only the success path; the module docstring of actions.py does
  not name `act`; item 4 of the 2026-12-20 entry in docs/decisions.md is
  still an **Unknown** about the Git warning.
- Not built: policy, verifier, replay, fake Jev, any Jev or Groq code.
- Next: docs/decisions.md entry, then push and PR. Then stale detection in
  the loop, policy, verifier, replay, fake Jev.
- Source of record: the owner's STATUS and terminal for the merges, commits,
  151 count and clean ruff run; git log; docs/decisions.md.
- Status: written on branch document-act, not pushed, not merged.

## 2026-12-20 - act tests, docs

- PR #72, merge f611f71: the four docs commits 1071f82, 1ab74ae, 6ef0af2
  and dc74841 for `act` (docs/actions-spec.md, docs/progress.md,
  docs/decisions.md). **Verified** for the merge hash from the owner's
  terminal.
- PR #73, merge 03d12fd, commit 1634692 "Close the act test gaps": 11 new
  test cases in tests/test_act.py (20 cases in 15 functions) and one added
  sentence in the module docstring of src/typed_browse/actions.py naming
  `act`; no change to `act` itself. 162 tests pass (151 + 11). **Verified**
  from the owner's terminal: the merge, the commit, 162 passed and ruff
  clean.
- Correction to the previous entry, stated as a correction and not a
  rewrite: that entry ends "written on branch document-act, not pushed, not
  merged", and its open-items bullet lists three act test gaps and the
  docstring as open. Both are out of date: document-act was merged as PR
  #72 and deleted locally and on origin; PR #73 closed the three gaps and
  named `act` in the docstring. **Verified** for the merges and the branch
  deletions from the owner's terminal.
- Docs on branch `act-gaps-docs`, not pushed, not merged: 85b05b4 "Update
  the actions spec for the act tests", docs/actions-spec.md only (section
  11 note corrected in place). **Verified** for the hash from the owner's
  terminal.
- Open items: `not_actionable` through `act` is covered for a click on a
  disabled button only; set_checked and fill on a disabled control through
  `act` are not covered. Item 4 of the two 2026-12-20 entries in
  docs/decisions.md is still an **Unknown** about the Git warning.
- Not built: policy, verifier, replay, fake Jev, any Jev or Groq code.
- Next: docs/decisions.md entry, then push and PR. Then stale detection in
  the loop, policy, verifier, replay, fake Jev.
- Source of record: the owner's STATUS and terminal for the merges, commits,
  162 count, clean ruff run and branch deletions; git log; docs/decisions.md.
- Status: written on branch act-gaps-docs, not pushed, not merged.

## 2026-12-21 - agent loop, first stale slice

- Correction to the entry before this one, stated as a correction and not a
  rewrite: its line "Status: written on branch act-gaps-docs, not pushed,
  not merged" is out of date: act-gaps-docs merged as PR #74 (31d132f) and
  is deleted locally and on origin. **Verified** by the owner's terminal.
- PR #75, merge 74dd7bb, commits ca74ac1 "Add agent loop tests"
  (tests/test_agent_loop.py, 280 lines, 9 test functions, 11 cases) and
  4595787 "Add agent loop" (src/typed_browse/agent/loop.py, 81 lines).
  173 tests pass (162 + 11); ruff clean. **Verified** by the owner's terminal.
- `run(page, source, *, max_steps) -> LoopResult` in
  src/typed_browse/agent/loop.py. Per step: observe, one decision from a
  fake DecisionSource, one act call with that snapshot's fingerprint. stale
  drops the decision and the next step re-observes; the stale step counts.
  done returns done with the reason carried and no verifier ran, so it is
  not a verified pass. not_actionable, bad_index and error end the run as
  error with the reason carried. A PlaywrightError from observe ends as
  error. Exhausting max_steps, or max_steps <= 0, returns blocked with "the
  step limit was reached". **Read from the code** (2026-12-21).
- Owner answers to the plan questions: Q1 to Q4 option a; the owner said so
  by proceeding, and it is recorded here that way. Q5, re-observe at the
  start of the next step: applied as option a; the owner's own answer is
  not recorded. The names, the Decision shape and the reason wordings are
  **Proposed**, not owner decisions.
- Test-first order held: the tests commit ca74ac1 is before the
  implementation commit 4595787.
- Git warned "LF will be replaced by CRLF" on add for both new files; this
  repeats the open autocrlf question, still unanswered.
- Not built: inert-action counting, retry, policy, verifier, replay, fake
  Jev, trace, config for max_steps, any Jev or Groq code. Unknown items
  carry unchanged. A non-int max_steps raises TypeError; not covered.
- Next: docs/decisions.md and docs/actions-spec.md entries on branch
  loop-docs, then the tests-only step for set_checked and fill on a disabled
  control through act.
- Source of record: the owner's terminal for the merge, the commits, the 173
  count, the clean ruff run and the branch deletions; git log;
  src/typed_browse/agent/loop.py and tests/test_agent_loop.py for the code
  reads.
- Status: written on branch loop-docs, not pushed, not merged.

## 2026-12-21 - act disabled control tests

- Correction to the 2026-12-21 entry headed "agent loop, first stale slice",
  stated as a correction and not a rewrite: its closing line "Status: written
  on branch loop-docs, not pushed, not merged" is out of date: loop-docs
  merged as PR #76 (d94d163) and is deleted locally and on origin.
  **Verified** by the owner's terminal.
- PR #77, merge 76364d6, commit 7663082 "Add act disabled control tests": two
  cases added to tests/test_act.py (40 lines),
  test_act_fill_disabled_email_is_not_actionable and
  test_act_set_checked_disabled_box_is_not_actionable. Both use
  disabled_submit_page.html, take the fingerprint from observe(), and assert
  not_actionable with the reason "the control is disabled" and that nothing
  was written (the Email value still reads "locked"; the Locked option box
  still reads "checked"). set_checked passes wanted=False so the call cannot
  take the already-set shortcut. 175 tests pass (173 + 2); ruff clean.
  **Verified** by the owner's terminal.
- Both cases passed on arrival, because actions.py already refuses a disabled
  control for every kind, so they were not written failing first. This closes
  the remaining act gap. tests/test_act.py holds 22 cases. **Read from the
  tests (2026-12-21)**.
- Owner decisions on the plan, three, taken as the recommended options by
  proceeding: separate functions; wanted=False; input_value plus a fresh
  observe. Recorded here that way, not as explicit answers.
- PR #76, merge d94d163, merged the three loop docs commits (progress,
  decisions, actions-spec blocked paragraph). Branches stale-loop, loop-docs
  and act-disabled-tests are deleted locally and on origin. **Verified** by
  the owner's terminal.
- Not built, unchanged: inert-action counting, retry, policy, verifier,
  replay, fake Jev, trace, config for max_steps, any Jev or Groq code. Open
  items carry unchanged, including Q5 (applied as option a, owner answer not
  recorded) and the autocrlf question.
- Next: docs/decisions.md entry on branch act-disabled-docs, then the next
  milestone slice (policy, verifier, replay, fake Jev).
- Source of record: the owner's terminal for the merges, the commits, the 175
  count, the clean ruff run and the branch deletions; git log;
  docs/actions-spec.md and tests/test_act.py for the reads.
- Status: written on branch act-disabled-docs, not pushed, not merged.

## 2026-12-21 - policy guard, first slice

- Correction to the entry before this one, stated as a correction and not a
  rewrite: its closing line "Status: written on branch act-disabled-docs, not
  pushed, not merged" is out of date: act-disabled-docs merged as PR #78
  (17e09dc) and is deleted locally and on origin. **Verified** by the owner's
  terminal.
- PR #79, merge 9912ebe "Merge pull request #79 from kachray/policy-guard",
  commits 9cda251 "Add policy guard tests" (tests/test_policy_guard.py, 228
  lines per git, 10 test functions, 11 cases) and 9d6fe67 "Add policy guard"
  (src/typed_browse/policy/guard.py, 44 lines per git). 186 tests pass (175 +
  11); ruff clean. **Verified** by the owner's terminal.
- `guarded_act(page, snapshot, index, kind, *, blocklist, text=None,
  wanted=None, timeout_ms=DEFAULT_ACTION_TIMEOUT_MS) -> ActionResult` in
  src/typed_browse/policy/guard.py. Checks the target control's
  accessible_label against a caller-supplied blocklist before act: equality
  after casefold and whitespace collapse; a match returns blocked with "the
  label is on the blocklist" without calling act. A missing index, a null
  label, or no match calls act unchanged with snapshot.fingerprint. The
  blocklist is required and keyword-only, with no default contents. **Read
  from the code** (2026-12-21).
- Owner answers: Q1 to Q5 and Fix A taken as the recommended options by
  proceeding: equality match; skip on null or missing; loop not wired in this
  slice; policy/guard.py with guarded_act; the reason string above; no
  separate fingerprint argument. Taken by proceeding, recorded here that way,
  not as explicit answers. Names and wordings are **Proposed**, not owner
  decisions.
- Test-first order held: the tests commit 9cda251 is before the
  implementation commit 9d6fe67.
- Not built: loop wiring (loop.run still maps blocked to error), URL
  allowlist, blocklist contents and source, recording of refusals, verifier,
  replay, fake Jev, any Jev or Groq code. A null-label control, for example a
  submit input with no value attribute, passes the label check. Open items
  carry unchanged, including Q5 of the loop (re-observe after stale) and the
  autocrlf question.
- Next: docs/decisions.md and docs/actions-spec.md entries on branch
  policy-docs, then the loop wiring slice or the verifier.
- Source of record: the owner's terminal for the merge, the commits, the 186
  count, the clean ruff run and the branch deletions; git log;
  src/typed_browse/policy/guard.py and tests/test_policy_guard.py for the
  code reads.
- Status: written on branch policy-docs, not pushed, not merged.

## 2026-12-21 - agent loop, policy guard wired

- PR #81, merge 2e5e0af, commits e7d32e1 "Test the loop with the policy
  guard" and 9336a74 "Run the policy guard in the loop".
- `run(page, source, *, max_steps, blocklist)` in
  src/typed_browse/agent/loop.py now calls `guarded_act` instead of `act`.
  `blocklist` is required and keyword-only.
- A blocked result from the wrapper ends the run at once with the wrapper's
  reason. The step-bound blocked stays. The two causes differ by reason:
  "the step limit was reached" and "the label is on the blocklist".
- 195 tests pass and ruff is clean, run on main after the PR #81 pull. 20
  of them are in tests/test_agent_loop.py.
- Not built: inert-action counting, retry, verifier, replay, fake Jev,
  trace, URL allowlist, blocklist contents, any Jev or Groq code.
- Correction: the "policy guard, first slice" entry says loop.run still
  maps blocked to error. That is out of date as of PR #81.

## 2026-12-22 - agent loop, done handling and inert actions

- PR #83, merge 9053903, commits f26fe18 "Test that the loop continues
  after a done action" and 033b16c "Continue the loop after a done action".
- A done act result now continues the loop. A source decision of kind
  "done" ends the run as done with "the source suggested done", without
  calling the guard. It is not a verified pass.
- PR #84, merge 17fdddd, commits a17a90d "Test that the loop blocks after
  inert actions" and 2261c97 "Block the loop after inert actions".
- `run` takes a required keyword-only `max_inert_steps`. After that many
  done actions in a row leave the snapshot unchanged, ignoring
  `observation_id`, the run ends as blocked with "the page did not change
  after repeated actions". A changed page or a stale result resets the
  count.
- 207 tests pass and ruff is clean, run on main after the PR #84 pull. 32
  of them are in tests/test_agent_loop.py.
- Not built: retry, verifier, replay, fake Jev, trace, URL allowlist,
  blocklist contents, any Jev or Groq code.

## 2026-12-22 - tidy layout

- Branch tidy-layout. The development context document moved to
  docs/development-context.md.
- Two fixtures renamed to end in _page, with their references updated.
- Six empty placeholder packages removed: api, demo_mode, eval, jev, llm and
  store.
- CLAUDE.md, both snapshot specs, the actions spec and decisions.md updated.
  The em dashes in earlier entries of this file are replaced with hyphens.
- 207 tests pass and ruff is clean, run on the branch after the code changes.

## 2026-12-23 - hotel verifier

- PR #87, merge 0324c2c, commits 54a31db "Test the hotel verifier" and
  d697fe3 "Verify the hotel goal from the final page".
- Added tests/fixtures/hotel_page.html, tests/test_hotel_verifier.py and
  src/typed_browse/verify/hotel.py.
- `verify_hotel` returns a pass flag and the failed checks: search city,
  applied filters, URL fragment and visible property details.
- The tidy layout branch is merged in d0a3be8.
- 217 tests pass and ruff is clean, run on main after the PR #87 pull.
- Not built: retry, replay, fake Jev, trace, URL allowlist, blocklist
  contents, the Wikipedia and Flights verifiers, any Jev or Groq code.

## 2026-12-23 - Jev API contract

- PR #89, merge 5d03526, commit e6de361 "Record the Jev API contract from
  TypeSafe docs".
- Added docs/jev-contract.md, taken from the TypeSafe pages and OpenAPI file
  downloaded on 2026-12-23. Documented behaviour only; no live call has been
  made.
- Still unknown, among others: timeouts, rate limit numbers and the error
  bodies for 401, 413, 415, 429 and 529.
- No code changed. 217 tests passed and ruff was clean on the branch before
  the file was added.
- Not built: retry, replay, fake Jev, trace, URL allowlist, blocklist
  contents, the Wikipedia and Flights verifiers, any Jev or Groq code.

## 2026-12-24 - fake Jev and response validation

- PR #91, merge 0dd9ab0, commits 858ca85 "Test Jev response validation and
  the fake client" and 2c779ed "Add Jev response validation and a fake
  client".
- Added src/typed_browse/jev/ with contract.py, validate.py and fake.py, and
  tests/test_jev_validate.py and tests/test_fake_jev.py.
- Choice questions only. instructions and criteria values are a string or
  null here, narrower than the documented types.
- A tie for the highest probability passes validation.
- 237 tests pass and ruff is clean, run on main after the PR #91 pull.
- Not built: the loop does not use jev/ yet and still takes the placeholder
  Decision. No HTTP client, retry, replay, trace, URL allowlist, blocklist
  contents, the Wikipedia and Flights verifiers, or any Groq code.

## 2026-12-24 - Jev decision source

- PR #93, merge c4ec4f8, commits a84e8b1 "Test the Jev decision source and
  new loop outcomes" and 8f8fa17 "Connect the Jev decision source to the
  loop".
- Added src/typed_browse/agent/jev_source.py and tests/test_jev_source.py.
  One request per step; only the target question of the chosen operation is
  used.
- The loop now ends as error on DecisionError and as blocked on a blocked
  decision, with no action in either case.
- 263 tests pass and ruff is clean, run on main after the PR #93 pull.
- Tested with FakeJev only. It has not been run against a real page.
- Not built: HTTP client, typing of text, confidence threshold, action
  history, retry, replay, trace, URL allowlist, blocklist contents, the
  Wikipedia and Flights verifiers, any Groq code.

## 2026-12-25 - offline hotel run

- PR #95, merge 0712a6d, commit 437fbf7 "Test a full offline run on the hotel
  page".
- Added tests/test_hotel_run.py. It runs the real loop, Jev decision source,
  guard, observe and act on the hotel fixture with FakeJev, then calls the
  hotel verifier.
- The full script passes the verifier. A script that says done before opening
  the property fails it on the URL and the property details.
- The test fills the city before the loop starts, so typing is not covered.
- 265 tests pass and ruff is clean, run on main after the PR #95 pull.
- No live API call has been made.

## 2026-12-25 - Jev HTTP client

- PR #97, merge 934ae89, commit c21a4bd "Add an HTTP client for Jev".
- Added src/typed_browse/jev/client.py and tests/test_jev_client.py. HttpJev
  sends one POST per ask with bearer auth, follows no redirects and does not
  retry.
- A client failure ends the run as error with no action. Its message carries
  no key, response body or request content.
- The 30 second default timeout is passed to httpx, which applies it to each
  network phase, not to the whole request. httpx also reads proxy and
  certificate settings from the environment by default. Neither was tested.
- 281 tests pass and ruff is clean, run on main after the PR #97 pull.
- Tested with a mock transport only. No live API call has been made.
- Not built: typing of text, confidence threshold, action history, retry,
  replay, trace, URL allowlist, blocklist contents, the Wikipedia and Flights
  verifiers, any Groq code.

## 2026-12-26 - typing through a text helper

- PR #99, merge 6845da3, commit e122778 "Type into text inputs through a text
  helper".
- Added src/typed_browse/llm/ with the helper interface, reply validation and
  a fake, and tests/test_field_text.py.
- Jev is now offered type_text for actionable text inputs that allow input.
  The prompt version is typedbrowse.jev-source.v2.
- The loop asks the helper only after the field passes the label check. A
  decision source now exposes its goal for that call.
- No text ends the run as blocked. A helper failure or invalid text ends it as
  error. Neither acts.
- A third hotel run starts with an empty city, types it and passes the
  verifier.
- 329 tests pass and ruff is clean, run on main after the PR #99 pull.
- Fake helper and FakeJev only. No live API call has been made.
- Not built: Groq client, helper call cap, confidence threshold, action
  history, retry, replay, trace, URL allowlist, blocklist contents, the
  Wikipedia and Flights verifiers.

## 2026-12-26 - decision provider change and rename

- The decision model is now Perplexity Decider v1.3 on NVIDIA NIM.
- PR #101, merge bbcd2e0: added docs/decider-contract.md.
- Merge d6be5e9, commit 114f635: the client posts to the NVIDIA endpoint and
  sends state as a JSON string.
- PR #103, merge fffdb60, commit d697186: renamed the project to MenuBrowse and
  jev/ to decider/, and removed docs/jev-contract.md.
- 336 tests pass and ruff is clean, run on main after the PR #103 pull.
- The hand-run live script was never committed and is not in the repo.
- No live API call has been made.

## 2026-12-27 - first live run

- PR #105, merge 4263ae2, commit 2077c8c: added scripts/live_hotel.py and
  tests/test_live_hotel.py. 354 tests pass and ruff is clean on main.
- One live run on the hotel page. Two calls succeeded and passed validation:
  type the city, then tick a filter.
- The third call timed out at 30 seconds. The run ended as error after 3 steps
  and the verifier failed, as expected for an unfinished run.

## 2026-12-27 - decision call retry

- PR #107, merge 7a3fcc3, commit 12a0bcc "Retry transient decision call
  failures".
- Added src/menu_browse/decider/retry.py and tests/test_decider_retry.py.
- The live script now uses the wrapper and records every attempt. One run can
  make up to 30 decision calls.
- 393 tests pass and ruff is clean, run on main after the PR #107 pull.
- The retry has not been exercised in a live run.

## 2026-12-27 - second live run

- Run on main at 6c1dcea. 7 decision calls, all 200, 0.6 to 13.2 seconds,
  12903 input tokens and 33 output tokens. No retry was needed.
- The city was typed, both filters were ticked and Search was clicked.
- The decider then chose Search three more times. The page did not change and
  the run ended as blocked after 8 steps.
- The verifier failed on the URL and the property details only.

## 2026-12-28 - action history

- PR #110, merge 3a9ad8d, commit 2b99ff3 "Send recent actions to the decider".
- The loop records each action that returned done and passes the history to the
  decision source. The decider source sends the last 10 entries in state.
- The prompt version is menubrowse.decider-source.v4.
- 408 tests pass and ruff is clean, run on main after the PR #110 pull.
- Not tested in a live run, so its effect on the repeated Search click is
  unknown.

## 2026-12-28 - third live run

- Run on main at a365083. 6 decision calls, all 200, 0.5 to 6.1 seconds, 12900
  input tokens and 28 output tokens. No retry was needed.
- The decider typed the city, ticked both filters, searched, opened Harbour
  House and said done. The verifier passed with no failures.
- This is the first full live pass. It is one run on a local page, and the city
  text came from the fake helper.

## 2026-12-29 - trace store and offline replay

- PR #113, merge 89e87cc, commit e1ce132 "Record runs and replay them
  offline".
- Added `src/menu_browse/store/`, recording and replay wrappers in `decider/`
  and `llm/`, `scripts/replay_hotel.py` and four test files.
- `scripts/live_hotel.py` now records to `traces/live_hotel.sqlite`.
- `scripts/replay_hotel.py` replays the latest finished record run with no key,
  runs the verifier itself and exits 0 only on a clean replay that passes.
- 440 tests pass and ruff is clean, run on main after the PR #113 pull.
- Tested with a scripted transport only. No live run has been recorded, so
  replay of a real trace is untested.
- Helper traces record the fake helper only, with no model or prompt version.
- Not built: per-step events, Groq client, inspector.

## 2026-12-29 - fourth live run, first recorded trace

- Run on main at e3b5a46. 6 decision calls, all 200, 0.7 to 2.8 seconds, 12900
  input tokens and 28 output tokens. No retry was needed.
- The verifier passed with no failures. This is the second full live pass in a
  row, both on the local page with the fake helper.
- The run was recorded to a trace with 7 calls. scripts/replay_hotel.py
  replayed it without a key: done in 6 steps, verifier passed, exit 0.
- The trace file is gitignored, so a fresh clone cannot replay it yet.

## 2026-12-30 - committed synthetic demo recording

- Branch demo-recording, commit d8fd8fe "Add synthetic hotel demo recording
  with replay tests". Not merged when this entry was written, so no PR number
  applies.
- Added demo/hotel.sqlite, scripts/record_demo.py, demo/README.md and
  tests/test_demo_replay.py with 6 tests. The recording is synthetic: made
  with FakeDecider and FakeFieldText, not model output, 7 calls in one record
  run. README.md gained a short offline replay part.
- 446 tests pass and ruff check . --no-cache is clean.
- A local clone in another folder on the same machine replayed the committed
  file: verifier passed, exit 0.
- Next slice: eval cases and safety fixtures.

## 2026-12-30 - first offline eval cases

- PR #116, merge 64a9e75, merged the synthetic demo recording into main.
- Branch eval-cases, commit a94e8fc "Add the first eight offline eval cases",
  on top of 64a9e75. Not merged when this entry was written.
- Added tests/test_eval_cases.py: 8 offline cases E01 to E08 and 3 safety
  tests, all with scripted choices and the fake text helper.
- 457 tests pass and ruff check . --no-cache is clean.
- The cases test the loop, guard and verifier, not model quality or injection
  resistance. The blocklist is local to the tests.
- Still to do: at least 20 cases and evals/report.md.

## 2026-12-31 - twenty eval cases and offline report

- PR #117, merge 1cc80d9, merged the eval-cases branch into main.
- Branch eval-report on top of 1cc80d9. Not merged when this entry was
  written.
- tests/test_eval_cases.py now has 20 cases E01 to E20 and 4 safety tests,
  one parametrized over four labels.
  New cases: E09 source blocked, E10 step limit, E11 timeout, E12 probabilities
  not summing to 1, E13 chosen option not highest, E14 helper error, E15
  helper empty, E16 helper non-string, E17 stale target then recovery, E18
  blocklist case and spacing, E19 injected Pay text present, E20 password and
  hidden controls absent.
- scripts/write_eval_report.py runs all 20 cases offline on the hotel fixture
  and writes evals/report.md. The report has no date, timing, totals or pass
  rate. tests/test_eval_report.py reruns the cases and fails if the committed
  report differs.
- 474 tests pass and ruff check . --no-cache is clean.
- Known, not changed under src/: the blocklist is an exact match on the
  normalised label, so Pay now is not blocked.

## 2026-12-31 - Wikipedia verifier on a local fixture

- Branch wikipedia-verifier. Not merged when this entry was written. The
  eval-report branch was merged into main (merge 8437d6e).
- src/menu_browse/verify/wikipedia.py adds verify_wikipedia(page, *, path,
  title), reusing Verdict from verify/hotel.py. It reads the page through its
  own Playwright calls and never reads the loop result.
- Pass rules: https on en.wikipedia.org with no port, path exactly the given
  path after percent-decoding both paths, empty query (fragment ignored);
  #firstHeading visible with stripped text equal to title; no visible
  .noarticletext notice. Failures: WRONG_URL, WRONG_TITLE, NO_ARTICLE,
  UNREADABLE (returned alone).
- Five invented fixtures under tests/fixtures/, title Marigold Lantern: target
  article, longer-title article, search results, missing article,
  disambiguation. No live Wikipedia call and no copied text.
- tests/test_wikipedia_verifier.py answers every browser request from a local
  fixture by page.route and aborts anything unmapped, so no test uses the
  network. 24 tests, parametrized cases included.
- 498 tests pass and ruff check . --no-cache is clean.
- Unknown until an opt-in live run: that the live page uses #firstHeading and
  .noarticletext.

## 2026-12-31 - step events and text helper call cap

- PR #119, merge e7bfcb4, merged the wikipedia-verifier branch into main.
- Branch trace-events on top of e7bfcb4, commit 680d652 "Record step events
  and cap text helper calls". Not merged when this entry was written.
- src/menu_browse/store/trace.py adds an events table: one row per step
  phase, with seq, step, kind and data. Kinds are observe, choose,
  field_text and act. Old databases get an empty events table on open.
- loop.run emits one event per phase through an optional event_sink. Events
  hold no typed text and no confidence value. Sink exceptions propagate.
- loop.run takes max_field_text_calls, default None for no cap. The live,
  replay and demo scripts pass 3. A capped call blocks the run with "the
  text helper call cap was reached".
- demo/hotel.sqlite regenerated with uv run python scripts/record_demo.py,
  fakes only. tests/test_demo_replay.py asserts the committed demo has
  events and that regeneration reproduces them.
- 516 tests pass and ruff check . --no-cache is clean.

## 2026-12-31 - offline trace inspector
- PR #120, merge 1b37d28, merged the trace-events branch into main.
- Branch inspector on top of 1b37d28, commit 463225a "Add the offline trace
  inspector". Not merged when this entry was written.
- scripts/inspect_run.py renders one recorded run as a static offline HTML
  page from a read-only database.
- 550 tests pass and ruff check . --no-cache is clean.
- The page's visual layout has not been confirmed in a browser.

## 2027-01-02 - URL allowlist, label blocklist, new-tab blocking
- PR #121, merge 3f02185, merged the inspector branch into main.
- Branch url-allowlist on top of 3f02185, commit c763ac3 "Enforce a URL
  allowlist and a shared label blocklist". Not merged when this entry was
  written.
- A URL allowlist in policy/urls.py and one shared label blocklist in
  policy/blocklist.py are enforced by plain code. The run takes a required
  allowlist argument.
- Any new tab is closed and ends the run blocked.
- 649 tests pass and ruff check . --no-cache is clean.
- Limits: a tab that opens more than 300 ms after a click can escape;
  intermediate redirect hops are not checked; the added waits slow the test
  suite.
