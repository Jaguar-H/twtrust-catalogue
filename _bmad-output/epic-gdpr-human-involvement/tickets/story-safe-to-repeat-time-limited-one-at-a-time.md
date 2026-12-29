---
tracker_id: ""
id: 3
type: story
title: "A run is safe to repeat: time-limited, one at a time, never leaves partial files"
parent: epic-gdpr-human-involvement
covers: [E01-REQ-04, E01-REQ-05, E01-REQ-14, E01-REQ-15, E01-REQ-16, E01-REQ-17]
okrs: []
invariants: [INV-1]
context: [plan/03-solutioning/human-involvement-architecture.md, plan/02-planning/open-questions.md]
after: [2]
assignee: ""
refined: true
hitl: false
risk: high
---

# A run is safe to repeat: time-limited, one at a time, never leaves partial files

## Description

The assessment never runs PseudoClient code and never edits the codebase. It stops within its time limit, rejects a second start while one is running, and leaves no partial files when a write fails or the target cannot be read or written.

## Requirements

- E01-REQ-04: The human-involvement agent shall execute zero PseudoClient code, services, and agents during an assessment.
- E01-REQ-05: The human-involvement agent shall leave every existing PseudoClient file, prior report, and cataloguing report unchanged.
- E01-REQ-14: IF the assessment runs past 300.00 seconds, THEN the human-involvement agent shall stop cleanly, write zero partial files, and release its lock.
- E01-REQ-15: IF an assessment is already running for the target, THEN the human-involvement agent shall reject the new start and leave the running assessment unaffected.
- E01-REQ-16: IF the target folder is missing or unreadable, THEN the human-involvement agent shall abort before reading any file. IF the output folder cannot be written, THEN the human-involvement agent shall abort without writing partial files.
- E01-REQ-17: IF writing the JSON or Markdown report fails, THEN the human-involvement agent shall remove any partial output and write no report file.

## Invariants & Boundaries

- Binding invariants: `INV-1` (read only)
- Must not change: the cataloguing agent's lock, report prefix, and file-name skip rule for cataloguing reports (the new agent adds its own names alongside them; cataloguing defaults stay the same).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| [E01-REQ-05] | Any run on the fixture tree | Hash of the fixture tree before and after is identical | Automated test |
| [E01-REQ-14] | Slow fake reader; limit forced low | Stops; zero new report files; lock released | Automated test with an injected clock |
| [E01-REQ-15] | Second start while the lock is held | Second start rejected; first run finishes with exactly one pair | Automated test |
| [E01-REQ-16] | Missing target; read-only output folder | Abort before any read; abort with zero files written | Automated test |
| [E01-REQ-17] | Injected write failure on the JSON file | Zero report files left; error reported | Automated test |

Verify: Start a run on a fixture, start a second run while the first is held, and confirm the second is rejected and the first leaves exactly one pair with the fixture tree unchanged.

## References

- parent — _bmad-output/epic-gdpr-human-involvement/epic-gdpr-human-involvement.md, section Requirements
- architecture — plan/03-solutioning/human-involvement-architecture.md, sections 4.3 and 6

## Notes

- Unknown: Do you ratify H4 (own lock name, kept in the system temp folder) and H7 (each reader call gets a timeout equal to the time left in the budget, and the budget covers writes)?
- Assumption: the lock and report-prefix changes are small and backward compatible with the cataloguing agent.
