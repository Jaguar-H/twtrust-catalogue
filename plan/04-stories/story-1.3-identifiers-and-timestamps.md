# Story 1.3 — Identifier and timestamp helpers

Status: Draft · Epic: E1 · Depends on: 1.1 · ACs: support for AC-01…24

## Story
As a report reader, I want identifiers and timestamps to follow the contract exactly and be
stable across runs, so that two audits can be compared and cited.

## Acceptance criteria
- [ ] `core/timestamps.py` renders display format `dd/MM/yyyy HH:mm:ss` and filename format
      `yyyyMMdd_HHmmss`, both from an injected `datetime` (no hidden `now()`).
- [ ] `core/ids.py` produces `PC-AGT-001`… and `WARN-001`… per report, zero-padded to 3,
      incrementing without gaps, and resetting for each new report.
- [ ] Padding does not truncate beyond 999: `PC-AGT-1000` is acceptable, not `PC-AGT-100`.
- [ ] Helpers are pure; no globals leaking between scans.
- [ ] Unit tests cover format strings, padding, gap-free sequences, and an out-of-range count.

## Tasks
1. Implement format constants in one place; assert against literal expected strings.
2. Implement small counter classes (`AgentIdSequence`, `WarningIdSequence`) or a single
   `IdAllocator` used by the orchestrator.
3. Include a test that a `datetime(2026, 12, 28, 14, 3, 11)` renders
   `28/12/2026 14:03:11` and `20261228_140311`.
4. Do not use `strftime` with locale-sensitive `%b`/`%x`; fixed numeric formats only.

## Dev notes
- `reportFileNamePrefix` must always equal the actual emitted filename prefix, including any
  collision suffix from story 5.1 — so expose a `prefix(...)` helper that the reporter also
  uses rather than formatting it in two places.
- Duration formatting lives here too if it keeps `Decimal` quantization in one spot.

## Definition of done
Format tests green and would fail on a `dd/MM/yyyy` vs `MM/dd/yyyy` regression.

## Dev agent record
_pending_

## QA results
_pending_
