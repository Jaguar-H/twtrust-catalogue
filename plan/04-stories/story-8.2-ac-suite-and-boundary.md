# Story 8.2 — Full AC suite and architecture boundary test

Status: Draft · Epic: E8 · Depends on: E1–E7 · ACs: AC-01…24

## Story
As a reviewer, I want every acceptance criterion covered by a test that would fail if the
behaviour were removed, so "green" actually means something.

## Acceptance criteria
- [ ] All 24 ACs map to at least one test, recorded in `05-delivery/verification-plan.md`.
- [ ] Test files match the planned layout: `test_preflight_and_lock.py`,
      `test_scanner_and_warnings.py`, `test_atomic_reporter.py`, `test_cli.py`,
      `test_architecture_boundary.py`, plus contract/model tests.
- [ ] AC-21 and AC-23/24 use injection, not real delays or real disk failures.
- [ ] AC-05 hashes the fixture tree before and after.
- [ ] AC-16 compares hashes **and** mtimes of the prior pair.
- [ ] Boundary test parses `core/**/*.py` with `ast` and forbids `typer`, `fastapi`, `uvicorn`,
      and provider SDK imports — including guarded ones.
- [ ] Repository-hygiene test forbids deployment artifacts and `0.0.0.0`.
- [ ] `--no-llm` determinism: two runs over the same tree produce byte-identical reports (R8).
- [ ] Evidence-gate tests: grounded accept, ungrounded reject, hallucinated evidence reject.
- [ ] Boundary test also forbids the provider SDK name inside `core/**`.
- [ ] No test depends on execution order or the wall clock; suite passes shuffled and repeated.

## Tasks
1. Fill gaps left by story-level tests; consolidate shared fixtures in `conftest.py`.
2. Add a `--strict-markers`/`-p no:randomly`-safe configuration and document the run command.
3. Verify fail-if-removed by spot-mutating three ACs and confirming the suite goes red.
4. Record the verification matrix.

## Dev notes
- Prefer asserting exact strings from the catalog over substrings; the strings are the contract.
- A test that passes with the feature deleted is worse than no test; that is the QA review's
  single question.
- Keep the boundary test independent of runtime imports so it catches dead-code imports too.

## Definition of done
Matrix complete, spot-mutation check performed and recorded, full suite green twice in a row.

## Dev agent record
_pending_

## QA results
_pending_
