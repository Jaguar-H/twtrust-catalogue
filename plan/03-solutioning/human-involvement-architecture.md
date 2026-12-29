---
title: "GDPR Human Involvement Agent — architecture note"
template: solution-design
version: 1.0.0
category: decisions
status: draft
created: 2026-12-29
updated: 2026-12-29
sources:
  - plan/02-planning/human-involvement-acceptance-criteria.md
  - plan/03-solutioning/human-involvement-plan.md
  - plan/02-planning/open-questions.md
  - plan/03-solutioning/architecture.md
  - plan/03-solutioning/execution-and-trigger-flow.md
  - src/twtrust_catalogue/core/orchestrator.py
  - src/twtrust_catalogue/core/lock.py
  - src/twtrust_catalogue/core/grounding.py
  - src/twtrust_catalogue/core/reporter.py
  - src/twtrust_catalogue/core/scanner.py
  - src/twtrust_catalogue/app.py
---

# GDPR Human Involvement Agent — architecture note

**Owner:** Winston (System Architect) · **Contract:** `../02-planning/human-involvement-acceptance-criteria.md` (HI-01 to HI-30) · **Rulings:** `../02-planning/open-questions.md` (H1 to H9, pending)

## Table of Contents

1. Executive summary
2. Problem and constraints
3. Options considered
4. Proposed solution
5. Integration and data flows
6. Operational and security posture
7. Rollout and risks
8. Cost and effort
9. Ruling changes I recommend
10. Open questions
11. Sign-off

---

## 1. Executive summary

The human-involvement agent should be a **sibling module** that reuses the cataloguing agent's safe building blocks: the read-only walker, the evidence gate, the atomic write-and-rollback, and the timer. It gets its own rules, models, lock name, and report renderer. Nothing in the cataloguing report or cataloguing schema changes.

Three things in the existing code need small, shared changes before this can work. The report prefix is hard-coded to the cataloguing name, the lock file name is fixed, and the scanner's skip pattern only knows the cataloguing report names.

The biggest design issue is in ruling **H2**. The evidence gate checks that a *value* appears in the file. It cannot prove an **Absent** result, because "no human gate here" is a negative claim with no span to point at. I recommend a revised H2 (section 9).

**Sign-off requested:** approve the sibling-module approach, the shared-code changes in section 4.3, and the ruling changes in section 9.

## 2. Problem and constraints

**Driver:** the spec requires a second, independent report that checks formal binding AI decisions for human review (CHK-01) and human override (CHK-02). It runs after every cataloguing run, including failed ones (HI-13).

**Binding constraints (from AGENTS.md and the existing architecture):**
- `core/` stays framework-free: no typer, fastapi, urllib, socket, vendor SDK, or `llm` import.
- The orchestrator never builds a network client. `app.py` wires the reader.
- The report schema is fixed by the spec. No new fields.
- The evidence gate must not be weakened. A value not verifiable in the file becomes Not determined with a warning.
- The agent is read-only for PseudoClient files. It only writes new files in the output folder.
- One deadline of 300 s covers inspection and writing (H7).

**Out of scope:** changing the cataloguing agent's behaviour or report.

## 3. Options considered

| Option | Strengths | Costs and risks | Fit |
|---|---|---|---|
| **A. Sibling module, shared safe pieces (recommended)** | Reuses tested code (walker, gate, atomic write, timer). Cataloguing untouched. Separate models keep the spec contract clean. | Four small shared changes (section 4.3). Needs its own tests for the shared changes. | Meets all rules. |
| B. Copy the cataloguing package | No shared-code risk. | Two copies drift apart. Doubles bug fixes and tests. Likely to break the "no new fields" rule quietly. | Rejected: maintenance cost. |
| C. One combined agent and one report | Single run, one lock. | Changes the cataloguing report or its schema. Breaks the separate-report rule. Mixes two sign-offs. | Rejected: breaks contract. |
| D. Do nothing | No work. | Fails the spec. The GDPR check is missing. | Rejected: not acceptable. |

Option A is the only one that meets the rules at reasonable cost. Option B is the honest fallback if the shared changes in section 4.3 turn out harder than expected.

## 4. Proposed solution

### 4.1 Components

```mermaid
flowchart LR
  CLI[CLI / standalone command] --> WIRE
  CAT[Cataloguing run] -->|any exit, H1| WIRE[app.py wiring]
  WIRE -->|scan ID| HI[HI orchestrator]
  WIRE -->|reader injected| HI
  HI --> WALK[shared walker]
  HI --> RULES[HI rules file - data only]
  HI --> CLS[classifier protocol]
  HI --> CHK[checks and roll-up]
  HI --> GATE[shared evidence gate, span form]
  HI --> LOCK[HI lock - own name]
  HI --> OUT[shared atomic write pair]
  OUT --> REPORTS[(output folder: new files only)]
```

### 4.2 Module layout (proposed)

| Module (under `core/`) | Job | Must not |
|---|---|---|
| `hi_config.py` | Target, output, scan ID, timeout 300 s | Do IO |
| `hi_schemas.py` | Summary, check, agent, warning models (camelCase) | Add fields beyond the spec |
| `hi_rules.py` + `rules/human_involvement_patterns.yaml` | Which files to read and what decision patterns look like (data only) | Hold code |
| `hi_checks.py` | CHK-01 and CHK-02 rules, aggregate roll-up, status rules | Call the reader |
| `hi_gate.py` | Span-based evidence check for verdicts (H2 revised) | Accept a value without a span |
| `hi_orchestrator.py` | Activation gate, read cataloguing report or fall back, walk, classify, check, roll up, write | Know CLI or HTTP |
| `hi_renderer.py` | JSON and Markdown from the same data | Re-derive values |

Shared (small changes, section 4.3): `scanner.py`, `reporter.py` (`resolve_prefix`), `lock.py`, `timestamps.py`.

The LLM reader for this agent is an injected protocol, like the cataloguing one. `app.py` wires it. `core/` imports nothing from `llm/`.

### 4.3 Shared-code changes (needed, small)

| Where | Today | Change | Why |
|---|---|---|---|
| `lock.py` | Fixed lock file per target | Accept a lock name (prefix) argument. Default keeps today's name. | HI must have its own lock name (H4, HI-28). |
| `reporter.py` `resolve_prefix` | Calls the cataloguing prefix function | Accept a prefix function argument. Default unchanged. | HI prefix is `gdpr_human_involvement_audit_` (HI-09). |
| `scanner.py` `_REPORT_FILENAME` | Matches only cataloguing report names | Also match HI names. | H5: the agent must not read its own reports. |
| `timestamps.py` | Cataloguing prefix stem | Add the HI stem next to it. | Same reason as above. |

Each change needs a test that fails if the new name is ignored. The cataloguing tests must stay green.

### 4.4 Hand-off (H1)

The hand-off lives in **`app.py` only**, not in the cataloguing orchestrator. The orchestrator's `run()` already holds the cataloguing lock inside its `with` block and releases it before returning. So the hand-off runs after the lock is free. It must run on every path, so the cataloguing call is wrapped in `try/finally`, catching the cataloguing exceptions (timeout, concurrent, preflight). The wiring layer creates the scan ID once and passes it to both agents.

## 5. Integration and data flows

```mermaid
sequenceDiagram
  participant U as Operator / CLI
  participant W as app.py wiring
  participant C as Cataloguing orchestrator
  participant H as HI orchestrator
  U->>W: run scan (activation)
  W->>W: create scan ID
  W->>C: run cataloguing
  C-->>W: result, or error, or nothing (inactive)
  W->>H: hand-off with scan ID (always, H1)
  alt cataloguing report valid
    H->>H: read report, linkage = Used
  else missing or malformed
    H->>H: standalone fallback + warning
  end
  H->>H: walk, classify, check CHK-01/02
  H->>H: roll up status, write JSON + MD
  H-->>W: result or error (cataloguing result unchanged)
```

**Failure behaviour:** the HI agent failing never changes the cataloguing result. Its errors are reported separately.

**Scan ID:** the spec wants one ID shared by both runs. The cataloguing report does not carry one, and its schema must not change. So the ID lives in the wiring layer and the HI report records it. This is ruling H10 (section 9).

## 6. Operational and security posture

- **Read-only:** the walker skips symlinks and reads only. The HI agent writes only in the output folder (HI-05).
- **No execution:** static reading only (HI-04). The LLM reader sees text, never runs it.
- **Grounding:** every verdict and value needs a verifiable span. Secret-looking values are dropped by the existing gate.
- **Lock outside the target:** the system temp folder, keyed by the target path (H4).
- **Time limit:** the deadline is checked between files. **Risk:** in LLM mode a single model call can run past the limit. Each call needs a timeout equal to the remaining budget (H7 addition).
- **Privacy:** reports carry relative paths and short findings. They must not copy source code beyond short evidence spans, which the gate caps at 4000 characters.

## 7. Rollout and risks

**Rollout:** build in the story order from the plan (S1 to S9). Each story ends with its tests passing. Ship behind the existing activation setting, so it stays off until enabled.

**Rollback:** the hand-off is one line in `app.py`. Removing it turns the agent off with no effect on cataloguing.

| Risk | Likelihood | Mitigation |
|---|---|---|
| "Absent" cannot be proven by a span (H2) | High | Revised H2 (section 9): record the search scope and the rule that found nothing. |
| Shared-code change breaks cataloguing | Medium | Defaults keep today's behaviour. Full cataloguing test run on each change. |
| LLM call overruns 300 s | Medium | Per-call timeout = remaining budget. Test with a slow fake reader. |
| The agent reads its own old reports | Low | H5 plus a fixture with existing reports. |
| Scan ID mismatch between the two reports | Low | Wiring creates the ID once. Test that both reports get the same ID. |

## 8. Cost and effort

- **Build:** nine stories, sized roughly as the plan. The shared changes (section 4.3) are small. `[ASSUMPTION: the sibling module takes about the same effort as the cataloguing build, minus the shared pieces it reuses.]`
- **Running cost:** the same as cataloguing. LLM calls are the only metered part, and they are optional (the deterministic reader works offline).
- **Team dependency:** none outside this repo.

## 9. Ruling changes I recommend

These are proposals only. The rulings file is unchanged until the operator ratifies them.

**H2 (revise): Absent needs a search record, not a span.**
- *Present* needs a verifiable span of the human gate or override.
- *Absent* needs: the files searched (scope), the patterns searched for, and a recorded "nothing found" result. It is not a span claim.
- If the scope is too thin to be sure, the result is **Not determined** with an *Incomplete static evidence* warning, not Absent.
- This keeps the no-guessing rule (AGENTS.md) while making Absent possible at all.

**H7 (add): per-call timeout.** Every reader call gets a timeout equal to the time left in the 300 s budget. A timeout becomes a warning and a Not determined result, never a silent overrun.

**H4 (clarify): lock name.** Say the HI lock uses its own name in the same temp folder. Sharing the cataloguing lock file would make the two agents block each other, which the spec does not ask for.

**H10 (new): scan instance ID.** The wiring layer creates the ID, passes it to both agents, and the HI report records it. The cataloguing report schema is not changed.

**H9 (keep, with a note): LLM-first classification.** Keep the proposed option A, but its verdicts must go through the revised H2 gate. The model may label a decision. Only a verifiable span or a recorded search can back its check results.

## 10. Open questions

| Question | Owner | Needed by |
|---|---|---|
| Ratify H2 revision, H7 addition, H4 clarification, H9 note, and new H10 | Operator | Before story S5 |
| Where the standalone command lives (new CLI command, same front door) | Architect with operator | Before story S1 |
| Confirm the walker and gate reuse by a small spike on the shared changes (section 4.3) | Dev | Before story S3 |

## 11. Sign-off

| Approver | Area | Status |
|---|---|---|
| Operator | Scope and rulings (H2, H4, H7, H9, H10) | Pending |
| Architect (Winston) | Design and shared-code changes | Drafted |
| Dev lead | Shared-code changes and test plan | Pending |
