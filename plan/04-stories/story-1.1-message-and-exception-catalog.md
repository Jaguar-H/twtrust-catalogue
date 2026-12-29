# Story 1.1 — Message catalog (UI, back-end, and report warning text)

Status: Draft · Epic: E1 · Depends on: R1, O1 · ACs: AC-18…24 text, AC-01/07/09 notices

## Story
As a maintainer, I want every string the agent can emit defined once — UI text, back-end
diagnostics, and the `warningMessage` values written into reports — so the CLI, the API, and the
audit artifacts match the specification exactly and cannot drift.

## Acceptance criteria
- [ ] `core/messages.py` holds **three** families, each as constants:
      1. **UI** text (AC-01, 02, 07, 09, 10…15, 16, 18…24) — verbatim from the spec.
      2. **Back-end** diagnostics (AC-10…15, 18…24) — verbatim from the spec.
      3. **`warningMessage`** report values per `acceptance-criteria.md` §7.2 (R1) — the six
         category/attribute combinations, two of which are given in spec §4.2 and four inferred
         by the same pattern.
- [ ] `core/exceptions.py` defines `CatalogueError` with `ui_message`, `backend_message`,
      `exit_code`, `http_status`, and subclasses for AC-18, 19, 20, 21, 22, 23, 24.
- [ ] Warning conditions (AC-10…15) are **not** exceptions.
- [ ] Category and attribute constants exist: `Unreadable file`, `Malformed file`,
      `Incomplete agent details`; `Agent name`, `Scope`, `Data consumed`, `Output`.
- [ ] A contract test asserts every constant against the literal spec string, character for
      character, including trailing periods and the `Not determined` casing.
- [ ] A test asserts no call site in `src/` contains a duplicated literal from the catalog
      (grep/AST check).

## Tasks
1. Transcribe the spec verbatim; do not "improve" punctuation or capitalisation.
2. Add the six `warningMessage` constants with a comment pointing at §4.2 and R1.
3. Implement error classes with the O1 exit/HTTP scheme.
4. Write `tests/test_contract_messages.py`, including a test that a deliberately altered string
      fails (proving the assertion is not vacuous).

## Dev notes
- Three families is a deliberate consequence of the spec: AC back-end lines are diagnostics, and
  §4.2's example shows different text inside the report's `warningMessage`. Conflating them is the
  single easiest way to be subtly non-compliant (R1).
- `AI cataloguing scan started.` and the completion lines have no back-end counterpart; do not
  invent one.
- Deduplication of UI warning notices belongs to the CLI (story 7.1), not here.

## Definition of done
Catalog test green; no third-party imports; each family independently asserted.

## Dev agent record
_pending_

## QA results
_pending_
