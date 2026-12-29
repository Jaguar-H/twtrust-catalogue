# Story 5.3 — Near-atomic dual write with rollback

Status: Draft · Epic: E5 · Depends on: 5.1, 5.2, ADR-003 · ACs: AC-23, AC-24

## Story
As an auditor, when a write fails I want nothing left behind, so an empty folder is a clear
signal and a half-written report is impossible to mistake for a real one.

## Acceptance criteria
- [ ] Both payloads are rendered in memory before any file is created.
- [ ] Writes go to `<prefix>.md.tmp` then `<prefix>.json.tmp`, each `fsync`ed.
- [ ] Commit order: Markdown `os.replace` first, JSON second (ADR-003).
- [ ] A failure writing/committing the JSON raises `JSON_WRITE_FAILED` (exit 5, HTTP 500).
- [ ] A failure writing/committing the Markdown raises `MD_WRITE_FAILED` (exit 5, HTTP 500).
- [ ] A **permission** failure while creating the folder or opening either file raises
      `OUTPUT_WRITE_DENIED` (AC-20), not a write-failure code — the distinction is in the spec.
- [ ] Deadline expiry mid-write (ADR-004/R7) raises `SCAN_TIMEOUT` after rollback.
- [ ] On failure, every path created by this run is unlinked: both `.tmp` files and any final
      file already renamed by this run. Paths from previous runs are untouched.
- [ ] After a failed run, the output folder contains no `agent_catalogue_audit_*` entry from
      that run — asserted by globbing.
- [ ] Cleanup is idempotent and never raises, even if files are already gone.

## Tasks
1. Track created paths in a local list; `finally`-style rollback only over that list.
2. Inject write failures in tests by monkeypatching `os.replace` for the JSON step and for the
      Markdown step, and by patching the file writer to raise mid-write.
3. Assert zero `.tmp` and zero final files remain in each failure case.
4. Test that a *previous* run's files survive a failed new run.

## Dev notes
- Do not attempt true two-file atomicity; document the residual window in README's known limits.
- Do not delete by glob on failure — only tracked paths, or a concurrent/completed previous run
  could be damaged if globbing is wrong. This is a data-loss bug waiting to happen.
- `fsync` the directory too if straightforward, to reduce the rename-durability window;
  document whether that was done.

## Definition of done
AC-23 and AC-24 green, each asserting an empty output folder and intact prior artifacts.

## Dev agent record
_pending_

## QA results
_pending_
