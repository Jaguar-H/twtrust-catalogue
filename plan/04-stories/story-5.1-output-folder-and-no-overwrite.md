# Story 5.1 — Output folder, prefix, no-overwrite, and the late write check

Status: Draft · Epic: E5 · Depends on: 1.3, 1.4, R5, R6 · ACs: AC-06, AC-16, AC-20

## Story
As an auditor, I want reports created where configured, never overwriting a prior audit, so
evidence accumulates and a denied write is reported cleanly instead of half-done.

## Acceptance criteria
- [ ] The configured output folder is created when missing, including parents, provided the
      nearest existing ancestor is writable (AC-06).
- [ ] Default output is `<target>/reports/`; an explicit path wins.
- [ ] The write check happens **now**, after inspection, not at start-up (AC-20 / R5). A denied
      write raises `OUTPUT_WRITE_DENIED` (exit 2, HTTP 403) with zero report files.
- [ ] Prior reports are never opened for writing, truncated, or replaced (AC-16). A second run's
      pair must leave the first pair's bytes and mtimes untouched.
- [ ] Prefix is exactly `agent_catalogue_audit_yyyyMMdd_HHmmss` derived from the scan start instant.
- [ ] Collision handling (R6): if that prefix already exists in the folder, wait for the next
      wall-clock second (bounded ≈2 s) and use that as the start instant, so the format is never
      broken. If the bound is exhausted, fail with a usage error — never overwrite, never suffix.
- [ ] `reportFileNamePrefix` in the report equals the emitted filename prefix, always.
- [ ] Report paths are confined to the output folder; a computed path that would escape it is a
      programming error and fails loudly.

## Tasks
1. Implement `ensure_output_dir(folder)` with a permission probe that creates nothing on failure.
2. Implement `resolve_start(dir) -> datetime` honouring R6 before the scan instant is fixed.
3. Tests: missing nested folder; explicit output; `chmod` read-only parent → AC-20 with zero
      files; same-second rerun → distinct prefixes and first pair unchanged; bound exhausted →
      usage error.
4. Assert the target tree is unmodified in every case (AC-05 interplay).

## Dev notes
- Creating the folder before the permission decision would make AC-20's "No audit reports were
  generated" false in spirit; probe first, create second.
- `mkdir(parents=True, exist_ok=True)` is fine; wrap errors into AC-20 rather than leaking
  `FileExistsError`/`PermissionError` to the user.
- Do not use `mkstemp` naming — the prefix shape is contractual.
- R6's wait is capped so a stuck clock or a hostile directory cannot hang the scan.

## Definition of done
AC-06, AC-16, AC-20 green; a failed run leaves the previous pair byte-identical.

## Dev agent record
_pending_

## QA results
_pending_
