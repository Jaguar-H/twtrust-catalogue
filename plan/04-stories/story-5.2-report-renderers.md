# Story 5.2 — JSON and Markdown from one model (AC-07)

Status: Draft · Epic: E5 · Depends on: 1.4 · ACs: AC-07

## Story
As an auditor, I want the machine report and the human report to contain identical data, so I can
quote either one in a finding without contradiction.

## Acceptance criteria
- [ ] `render_json(report)` emits the §3.2/§3.3/§3.4 keys in the documented order, 2-space indent,
      UTF-8, no BOM, trailing newline, `allow_nan=False`.
- [ ] `scanDurationSeconds` serializes as a JSON number with two decimals (`18.42`).
- [ ] `render_markdown(report)` reproduces the spec §4.2 layout exactly: `#` title, bullet summary
      in order, blank line, `## Discovered agents`, table with the seven exact headers, blank line,
      `## Warnings`, five exact headers.
- [ ] Separator row style is `| --- | --- | … |` (spaces around dashes), matching §4.2.
- [ ] `Informational notice` renders `(none)` when the field is empty; an empty `affectedAttribute`
      renders as an empty cell.
- [ ] Multi-line scope/data/output values collapse to a single line; `|` is escaped so columns
      cannot break.
- [ ] **Parity test**: parse the Markdown back into records and compare field-by-field with the
      JSON, including row order and every identifier.
- [ ] Golden test: the spec §4.2 example, built as a model, renders byte-identically for both files.

## Tasks
1. Implement both renderers as pure functions over `AuditReport`; no clock, no filesystem.
2. Implement a small table writer with escaping and the `| --- |` separator.
3. Write the parity test as the primary AC-07 evidence (not a snapshot of one file).
4. Port the §4.2 exemplar verbatim into a golden fixture and assert equality.

## Dev notes
- Parity must be structural: both renderers consume the same object, so the test proves the
  renderers agree rather than that two code paths happen to match today.
- Do not pull a Markdown library for the test; split on unescaped `|`, strip, unescape.
- The `(none)` rule applies only to the informational notice; do not apply it to `affectedAttribute`.
- Keep `Decimal` through formatting; never round a float.

## Definition of done
AC-07 green via parity + golden equality with the spec example.

## Dev agent record
_pending_

## QA results
_pending_
