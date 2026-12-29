# Story 1.4 — Report models and camelCase serialization

Status: Draft · Epic: E1 · Depends on: 1.1, 1.3 · ACs: AC-07 (enabler)

## Story
As an integrator, I want one `AuditReport` model that serializes to the exact JSON key set
and renders the exact Markdown layout, so the two artifacts can never disagree.

## Acceptance criteria
- [ ] `core/schemas.py` defines `AuditReport`, `AgentRecord`, `WarningRecord` with
      snake_case fields and camelCase aliases; `populate_by_name=True` so both work.
- [ ] `model_dump(by_alias=True)` emits exactly the key sets in
      `acceptance-criteria.md` §8, in that order, with **no** extra keys.
- [ ] `total_agents_discovered` and `warning_count` are derived from the lists in a
      validator; supplying contradictory values is impossible via the public API.
- [ ] `scan_status` is constrained to `Completed` / `Completed with warnings` and is derived
      (R4): any warning → `Completed with warnings`.
- [ ] `scan_duration_seconds` is a `Decimal` quantized to 2 dp and validated `<= 300.00`.
- [ ] `source_file_location` is validated as relative (no leading `/`), forward-slashed.
- [ ] `informational_notice` is `""` when agents exist; enforcing the zero-agent pairing is
      a validator concern, not a renderer concern.
- [ ] JSON serialization forbids `NaN`/`Infinity` and never stringifies numbers.

## Tasks
1. Define models with `alias_generator=to_camel` and explicit `model_config`.
2. Add validators for derived counts, status, duration bounds, notice/agent pairing.
3. Add a `siblings()` helper returning the two filenames so both renderers agree.
4. Test the exact key list with `list(dumped.keys()) == [...]` (order-sensitive), plus a
   negative test injecting an unknown field.

## Dev notes
- Do not model `warningMessage` as an enum; it is the fixed back-end string from the catalog.
- Keep rendering out of the model entirely — no `to_markdown()` in `schemas.py`.
- AC-07 ("identical data") is what this model makes structural; AC-08 is the duration criterion and
  lives in story 6.2. Do not conflate them.

## Definition of done
Key-order test and derived-count tests green; `ruff` clean.

## Dev agent record
_pending_

## QA results
_pending_
