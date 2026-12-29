# Story 4.2 — `Not determined` and incomplete-detail warnings

Status: Draft · Epic: E4 · Depends on: 4.1, R1 · ACs: AC-10, AC-11, AC-12, AC-13

## Story
As an auditor, I want every unprovable attribute named explicitly, so a sparse agent record is
visibly incomplete rather than quietly blank or quietly guessed.

## Acceptance criteria
- [ ] A missing attribute is set to exactly `Not determined` in the agent record — same casing, no
      parentheses, no trailing period.
- [ ] One `Incomplete agent details` warning is emitted **per missing attribute per agent**, with
      `affectedAttribute` from the fixed set: `Agent name`, `Scope`, `Data consumed`, `Output`.
- [ ] `warningMessage` uses the §7.2 mapping (R1): e.g. for output,
      `Agent output was not extracted statically and was recorded as Not determined.`
- [ ] `sourceFileLocation` on the warning is the agent's file, **relative** to the target root.
- [ ] An agent missing all four attributes yields four warnings, not one combined row.
- [ ] Warning order is deterministic: agent order, then attribute order
      (`Agent name` → `Scope` → `Data consumed` → `Output`).
- [ ] `scanStatus` becomes `Completed with warnings` and scanning continues (R4).
- [ ] CLI prints each of AC-10…13's UI notices at most once per run (verified in 7.1).

## Tasks
1. Drive the mapping from one ordered table shared with the message catalog so warning IDs and
      strings cannot drift.
2. Fixtures: one complete agent, one missing name+scope, one missing all four, one complete-only
      control. Assert exact counts, order, attributes, and messages.
3. Assert the agent values equal `Not determined` exactly (a typo here silently breaks the audit).

## Dev notes
- Do not reuse the AC back-end diagnostic strings here; the report field has its own text (R1).
  This is the most common place to get "almost compliant".
- "Per missing attribute" means a single agent with a vague docstring can legitimately produce up
  to four warnings; that is intended, not noise.
- Never guess a value to avoid a warning. The warning is the feature.

## Definition of done
AC-10…13 green with exact-string assertions on the report text, the UI line, and the back-end line.

## Dev agent record
_pending_

## QA results
_pending_
