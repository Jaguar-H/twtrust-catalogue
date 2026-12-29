# Story 3.4 — Unreadable-file handling

Status: Draft · Epic: E3 · Depends on: 3.1, Q7 ruling · ACs: AC-14

## Story
As an auditor, I want files I cannot read to appear as warnings, so a gap in coverage is
visible rather than hidden.

## Acceptance criteria
- [ ] `PermissionError` or an unresolvable `OSError` while reading a candidate file is caught
      per file; the scan continues.
- [ ] Exactly one `Unreadable file` warning per affected file, with the §7.2 report text and an
      empty `affectedAttribute`; `sourceFileLocation` is relative to the target root.
- [ ] The file is not retried; it is not treated as malformed.
- [ ] Non-candidate files that fail to read do not produce warnings (avoid noise from binaries
      that were never going to parse).
- [ ] Deterministic ordering of the resulting warnings (sorted by path).
- [ ] AC-14 notice appears at most once in CLI output regardless of how many files failed.

## Tasks
1. Wrap per-file reads in a narrow `try/except (PermissionError, OSError)`.
2. Inject the failing read in tests via a monkeypatched open helper (deterministic, root-safe).
3. Add one optional real-`chmod(0o000)` test that skips when `os.geteuid() == 0` (Q7).
4. Assert both the warning record and the CLI notice deduplication.

## Dev notes
- Keep `OSError` handling narrow: a `PermissionError` is `OSError`, so order the except clauses
  deliberately and re-raise anything that indicates a programming bug (e.g. `ValueError`).
- The decision "candidate only" avoids labelling unreadable `node_modules` noise as findings;
  document the choice in the ruleset comments.
- Do not silently log to stderr and continue; the warning is the record.

## Definition of done
AC-14 green with the injected test; real-permission test either passes or skips with reason.

## Dev agent record
_pending_

## QA results
_pending_
