# Story 6.1 — Pipeline assembly and status derivation

Status: Draft · Epic: E6 · Depends on: E2, E4, E5 · ACs: AC-07, AC-09 (and the spine of AC-03…24)

## Story
As either front door, I want one callable that runs the whole scan and returns the report paths,
so no door re-implements sequencing, ordering, or error mapping.

## Acceptance criteria
- [ ] `ScanOrchestrator(config).run() -> ScanResult` performs exactly the ordered steps in
      `architecture.md` §4, including the late write check.
- [ ] `ScanResult` carries both absolute paths, agent count, warning count, and status.
- [ ] Status derivation (R4): `Completed with warnings` whenever `warningCount > 0`; otherwise
      `Completed`. This applies whether or not agents were found.
- [ ] Zero agents and zero warnings → `Completed`, both reports written, `informationalNotice` set
      (AC-09).
- [ ] Zero agents with warnings → `Completed with warnings`, notice still set.
- [ ] `scanTimestamp` is captured once and reused for the filename, summary field, and every agent
      and warning row.
- [ ] `PC-AGT-NNN` and `WARN-NNN` are assigned after deterministic sorting, with no gaps.
- [ ] Lock released on every path; unexpected exceptions still trigger rollback and map to a
      generic failure.

## Tasks
1. Implement the pipeline with explicit steps; no nested conditionals beyond the gates.
2. Assemble and sort warnings once, then allocate identifiers.
3. Tests: happy path, zero-agent path, warnings path; assert file count, counts, status, and that
      all timestamps in the document are the same string.
4. Assert lock state after each failure injection.

## Dev notes
- One instant, one string: a report where the summary and a row disagree on the timestamp is a
  defect even if both are "valid" times.
- Warning ordering must be deterministic (sorted by relative path, then category order) or
  `WARN-NNN` is meaningless between runs.
- Do not log absolute target paths into shared logs; relative paths are enough for diagnostics.

## Definition of done
AC-07 and AC-09 green end-to-end; a lock-leak test passes on every failure path.

## Dev agent record
_pending_

## QA results
_pending_
