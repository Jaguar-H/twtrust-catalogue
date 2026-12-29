---
tracker_id: ""
id: 2
type: story
title: "Incomplete or broken input still yields an honest report"
parent: epic-gdpr-human-involvement
covers: [E01-REQ-10, E01-REQ-12, E01-REQ-13]
okrs: []
invariants: [INV-2]
context: [plan/03-solutioning/human-involvement-architecture.md, plan/02-planning/open-questions.md]
after: [1]
assignee: ""
refined: true
hitl: false
risk: high
---

# Incomplete or broken input still yields an honest report

## Description

When the cataloguing report is missing or broken, or some source files cannot be read or parsed, the reviewer still gets a report. It is marked Completed with warnings, names each problem, and never reports a result it cannot back up.

## Requirements

- E01-REQ-10: IF the cataloguing report is missing or cannot be parsed, THEN the human-involvement agent shall run in standalone fallback mode, record a warning with its category and path, and set status to Completed with warnings.
- E01-REQ-12: IF a source file is unreadable or malformed, THEN the human-involvement agent shall skip that file, record a warning with its category and path, and continue the assessment.
- E01-REQ-13: WHEN the output folder already holds earlier reports, the human-involvement agent shall leave them unchanged and skip them during discovery.

## Invariants & Boundaries

- Binding invariants: `INV-2` (grounded verdicts; a check with weak evidence is Not determined with a warning)
- Must not change: the earlier reports and cataloguing reports in the output folder.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| [E01-REQ-10] | No cataloguing report | Standalone mode; warning Missing cataloguing report; Completed with warnings | Automated test |
| [E01-REQ-10] | Malformed cataloguing report | Standalone mode; warning Malformed cataloguing report with path | Automated test |
| [E01-REQ-12] | One unreadable and one malformed file | Both skipped with warnings; the rest is assessed | Automated test with a fixture under tests/fixtures/human-involvement/ |
| [E01-REQ-13] | Output folder with earlier human-involvement and cataloguing reports | Earlier files byte-identical; new pair written; earlier reports not read | Automated test |

Verify: Run the scan on the broken-input fixture; confirm the warning list, status Completed with warnings, and that earlier files in the output folder are unchanged.

## References

- parent — _bmad-output/epic-gdpr-human-involvement/epic-gdpr-human-involvement.md, section Requirements
- rulings — plan/02-planning/open-questions.md, H2

## Notes

- Unknown: Do you ratify the revised H2 rule: an Absent result needs a recorded search of the scanned files, not a span of text? Without it, this story can only emit Not determined for Absent cases.
