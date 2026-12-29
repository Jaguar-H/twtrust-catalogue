---
tracker_id: ""
type: epic
title: "GDPR right to human involvement assessment"
parent: ""
covers: []
okrs: []
invariants: [INV-1, INV-2, INV-3]
sources:
  - plan/02-planning/human-involvement-acceptance-criteria.md
  - plan/03-solutioning/human-involvement-plan.md
  - plan/03-solutioning/human-involvement-architecture.md
  - plan/02-planning/open-questions.md
  - AGENTS.md
companions: []
after: []
refined: true
risk: high
---

# GDPR right to human involvement assessment

## Description

After every AI cataloguing run, a second agent reads the PseudoClient codebase and checks whether formal binding AI decisions (approve, reject, risk-rate a person) have a human review gate (CHK-01) and a human override (CHK-02). It writes a matching JSON and Markdown report with one overall status. It sits beside the cataloguing agent and shares its safe building blocks, but its report and rules are its own.

## Outcome

A compliance reviewer gets, after each scan, one trustworthy report that states whether human involvement is present, absent, or not determined, with evidence and warnings, and never leaves partial files or touches the codebase.

## OKRs

The source defines no OKRs or baselines, so none are mapped here. See Notes.

## Invariants

- **INV-1 — Read only:** The human-involvement agent shall modify zero existing files in the PseudoClient codebase and shall write new files only inside the configured output folder.
- **INV-2 — Grounded verdicts:** The human-involvement agent shall record a Present, Absent, or Not applicable check result only when it has verifiable evidence for it, and shall otherwise record Not determined with a warning.
- **INV-3 — Fixed contract:** The human-involvement agent shall not add any field to its reports beyond the specification's field list.

## Requirements

- **E01-REQ-01 — Start after cataloguing:** WHEN the AI cataloguing run ends with any outcome, the human-involvement agent shall start with the same scan instance identifier.
- **E01-REQ-02 — Check decisions:** WHEN the human-involvement agent inspects a formal binding AI decision, the human-involvement agent shall evaluate it against CHK-01 and CHK-02 and record relative source file evidence for each finding.
- **E01-REQ-03 — Assistive agents:** WHEN a catalogued agent is classified as assistive non-binding, the human-involvement agent shall set its human involvement status to Not applicable.
- **E01-REQ-04 — Static only:** The human-involvement agent shall execute zero PseudoClient code, services, and agents during an assessment.
- **E01-REQ-05 — No edits:** The human-involvement agent shall leave every existing PseudoClient file, prior report, and cataloguing report unchanged.
- **E01-REQ-06 — Check results:** WHEN the human-involvement agent finishes evaluating CHK-01 and CHK-02, the human-involvement agent shall assign each check one result (Present, Absent, Not determined, or Not applicable) by the aggregate rule.
- **E01-REQ-07 — Overall status:** WHEN at least one formal binding decision is evaluated and both checks are Present, the human-involvement agent shall set overall status to Compliant. IF either check is Absent, THEN the human-involvement agent shall set overall status to Non-compliant. IF no check is Absent and at least one is Not determined, THEN the human-involvement agent shall set overall status to Not determined.
- **E01-REQ-08 — Paired reports:** WHEN an assessment completes, the human-involvement agent shall write one JSON file and one Markdown file that share the prefix gdpr_human_involvement_audit_yyyyMMdd_HHmmss and contain identical data.
- **E01-REQ-09 — Zero decisions:** IF zero formal binding decisions are detected, THEN the human-involvement agent shall set both checks to Not applicable, set overall status to Compliant, and add the fixed informational notice.
- **E01-REQ-10 — Missing or broken cataloguing report:** IF the cataloguing report is missing or cannot be parsed, THEN the human-involvement agent shall run in standalone fallback mode, record a warning with its category and path, and set status to Completed with warnings.
- **E01-REQ-11 — Manual start:** WHEN an authorised user starts the assessment without a cataloguing report path, the human-involvement agent shall generate a new scan instance identifier and run in standalone fallback mode.
- **E01-REQ-12 — Skip bad files:** IF a source file is unreadable or malformed, THEN the human-involvement agent shall skip that file, record a warning with its category and path, and continue the assessment.
- **E01-REQ-13 — Keep earlier reports:** WHEN the output folder already holds reports from an earlier scan instance, the human-involvement agent shall leave them unchanged and skip them during discovery.
- **E01-REQ-14 — Time limit:** IF the assessment runs past 300.00 seconds, THEN the human-involvement agent shall stop cleanly, write zero partial files, and release its lock.
- **E01-REQ-15 — One at a time:** IF an assessment is already running for the target, THEN the human-involvement agent shall reject the new start and leave the running assessment unaffected.
- **E01-REQ-16 — Target and output access:** IF the target folder is missing or unreadable, THEN the human-involvement agent shall abort before reading any file. IF the output folder cannot be written, THEN the human-involvement agent shall abort without writing partial files.
- **E01-REQ-17 — Write failures:** IF writing the JSON or Markdown report fails, THEN the human-involvement agent shall remove any partial output and write no report file.
- **E01-REQ-18 — Output folder:** WHEN the output folder is missing and writable, the human-involvement agent shall create it before writing the reports.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Auditor gets a verdict report after every cataloguing run | E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-06, E01-REQ-07, E01-REQ-08, E01-REQ-09, E01-REQ-11, E01-REQ-18 | INV-2, INV-3 | none |
| **S2** | Incomplete or broken input still yields an honest report | E01-REQ-10, E01-REQ-12, E01-REQ-13 | INV-2 | none |
| **S3** | A run is safe to repeat: time-limited, one at a time, never leaves partial files | E01-REQ-04, E01-REQ-05, E01-REQ-14, E01-REQ-15, E01-REQ-16, E01-REQ-17 | INV-1 | none |

## Done when

- Running the scan on the synthetic fixtures produces a matched JSON and Markdown pair whose overall status follows the roll-up rules (Compliant, Non-compliant, Not determined), with zero edits to the fixture tree.
- Running the scan with a missing or malformed cataloguing report produces a standalone-fallback report with a warning and does not fail.
- Forced timeout, concurrent start, and write failure each leave zero partial files and no held lock.
- The cataloguing agent's own tests still pass unchanged.

## Boundaries

- Non-goal: changing the cataloguing agent's behaviour, report, or schema.
- Non-goal: running PseudoClient code, or any network or LLM call in this epic's first build (deterministic reader only; the LLM-first option is parked, see H9).
- Non-goal: any HTTP serving or UI for this agent.
- Non-goal: git commit, push, or publish.
- Touch point: shared lock naming, report prefix, and file-name skip rule in the cataloguing core — the change keeps cataloguing defaults; owner: this epic (see Notes).

## References

- source — plan/02-planning/human-involvement-acceptance-criteria.md, section 2 (HI-01 to HI-30)
- architecture — plan/03-solutioning/human-involvement-architecture.md, sections 4.2 to 4.4
- plan — plan/03-solutioning/human-involvement-plan.md, section 3
- rulings — plan/02-planning/open-questions.md, H1 to H9

## Notes

- Assumption: Slicing follows the journey rule, not the plan's build steps. The plan's S1 to S9 list is kept as the engineering breakdown inside the three stories; it is not used as tickets. Reason: horizontal layers are not allowed as stories. Confirm with the user.
- Assumption: Standalone epic at top level, because the capability is one feature and not a set of initiatives. Confirm with the user.
- Open question: Ratify the revised H2 (an Absent result is backed by a recorded search, not a span). Blocks S2 and the Absent path of S1. Owner: operator.
- Decision (operator): H10 — the system generates the scan instance identifier for the first cataloguing scan; the human-involvement run shares it.
- Decision (operator): H9 — deterministic reader first; LLM-first reader parked.
- Open question: Ratify H4 (own lock name, kept in the temp folder) and H7 (per-call timeout, budget includes writes). Blocks story 3. Owner: operator.
- Assumption: The source defines no OKRs or baselines. If the business later adds targets, they map to this epic and need a dated Decision.
- Assumption: Touch points are shared core code (lock name, report prefix, skip rule). Owner: this epic, because cataloguing must keep its current defaults.
