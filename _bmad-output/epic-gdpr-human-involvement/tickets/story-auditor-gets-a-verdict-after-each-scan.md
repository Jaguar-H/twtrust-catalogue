---
tracker_id: ""
id: 1
type: story
title: "Auditor gets a verdict report after every cataloguing run"
parent: epic-gdpr-human-involvement
covers: [E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-06, E01-REQ-07, E01-REQ-08, E01-REQ-09, E01-REQ-11, E01-REQ-18]
okrs: []
invariants: [INV-2, INV-3]
context: [plan/03-solutioning/human-involvement-architecture.md, plan/02-planning/human-involvement-acceptance-criteria.md]
after: []
assignee: ""
refined: true
hitl: false
risk: high
---

# Auditor gets a verdict report after every cataloguing run

## Description

After a cataloguing run, the reviewer gets one JSON and one Markdown report that state whether each formal binding decision has a human gate and a human override, and an overall status. The same flow also covers the manual start and the case with zero decisions.

## Requirements

- E01-REQ-01: WHEN the cataloguing run ends, the human-involvement agent shall start with the same scan instance identifier.
- E01-REQ-02: WHEN a formal binding decision is inspected, the human-involvement agent shall check it against CHK-01 and CHK-02 and record relative source file evidence.
- E01-REQ-03: WHEN a catalogued agent is assistive, the human-involvement agent shall set its human involvement status to Not applicable.
- E01-REQ-06: WHEN both checks are evaluated, the human-involvement agent shall give each check one result by the aggregate rule.
- E01-REQ-07: WHEN at least one formal binding decision exists and both checks are Present, the human-involvement agent shall set overall status to Compliant. IF either check is Absent, THEN the human-involvement agent shall set overall status to Non-compliant. IF no check is Absent and one is Not determined, THEN the human-involvement agent shall set overall status to Not determined.
- E01-REQ-08: WHEN the assessment completes, the human-involvement agent shall write one JSON and one Markdown file with the shared prefix gdpr_human_involvement_audit_yyyyMMdd_HHmmss and identical data.
- E01-REQ-09: IF zero formal binding decisions are detected, THEN the human-involvement agent shall set both checks to Not applicable, set overall status to Compliant, and add the fixed informational notice.
- E01-REQ-11: WHEN a user starts the assessment with no cataloguing report path, the human-involvement agent shall generate a new scan instance identifier and run in standalone mode.
- E01-REQ-18: WHEN the output folder is missing and writable, the human-involvement agent shall create it before writing the reports.

## Invariants & Boundaries

- Binding invariants: `INV-2` (grounded verdicts), `INV-3` (fixed contract)
- Must not change: the cataloguing agent's report, schema, and behaviour.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| [E01-REQ-07] | Synthetic desk with one formal binding decision, both checks evidenced | Overall status Compliant; both files written with one shared prefix | Automated test at the public seam, fixture under tests/fixtures/human-involvement/ |
| [E01-REQ-07] | Same desk with the human gate removed | Overall status Non-compliant | Automated test |
| [E01-REQ-09] | Synthetic desk with zero decisions | Both checks Not applicable; Compliant; notice present | Automated test |
| [E01-REQ-01, E01-REQ-11] | Hand-off with scan ID; manual start with no path | Same scan ID in both runs; new ID for manual start | Automated test |
| [E01-REQ-08] | Any completed run | Two files, identical data, same prefix | Automated test |

Verify: Run the scan on the synthetic compliant fixture and the non-compliant fixture from the command line; confirm two matched files per run and the expected overall status in each.

## References

- parent — _bmad-output/epic-gdpr-human-involvement/epic-gdpr-human-involvement.md, section Requirements
- architecture — plan/03-solutioning/human-involvement-architecture.md, sections 4 and 5

## Notes

- Decision (operator): H10 — the system generates the scan instance identifier for the first cataloguing scan, and the human-involvement run shares it.
- Decision (operator): H9 — deterministic reader first; LLM-first reader parked.
- Assumption: the deterministic reader is the first build; the LLM reader is not part of this story.
