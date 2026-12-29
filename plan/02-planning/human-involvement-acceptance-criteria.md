# Acceptance Criteria — TWTrust GDPR Human Involvement Agent v1.0

Phase: 2 Planning · Status: **draft, awaiting ratification of rulings H1–H9 in `open-questions.md`**
Contract source: the GDPR right-to-human-involvement specification v1.0 (Confidential, Copyright 2026 Thoughtworks).

**Rule for this file:** each line restates one spec criterion in our own words, with the spec ID for
traceability. It adds no requirements. Where the spec is silent or conflicts, the ruling is the `H` item
named in the last column. Do not paste spec text here (AGENTS.md).

IDs use the `HI-` prefix so they never clash with the cataloguing agent's `AC-01…AC-24`.

---

## 1. Scope

A second agent that runs after the AI cataloguing agent finishes, in the same scan instance. It reads the
PseudoClient codebase statically and checks **formal binding AI decisions** (decisions with legal or similar
significant effect, such as approving, rejecting, or risk-rating a customer) for two safeguards:

- **CHK-01 Human review or approval gate:** a human must approve before the decision takes effect.
- **CHK-02 Human override capability:** a reviewer can change or reject the decision.

It writes one JSON report and one Markdown report, both timestamped, inside the output folder. It never runs
PseudoClient code and never changes existing files.

---

## 2. Acceptance criteria

Status column: **SPEC** = stated in the spec · **RULING** = spec silent or conflicting, decided in `open-questions.md`.

### 2.1 Happy path

| ID | Spec | Criterion (our words) | Status |
|---|---|---|---|
| HI-01 | AC-01 | Starts automatically when cataloguing exits with a valid report and no other assessment is running. Uses the same scan ID and records the report name and start time (`dd/MM/yyyy HH:mm:ss`). | SPEC + H1 |
| HI-02 | AC-02 | Traverses code, config, routing logic and interface files. Separates strict Article 22 decisions from assistive logic. Checks every formal binding decision against CHK-01 and CHK-02, with relative file evidence. | SPEC + H2 |
| HI-03 | AC-03 | Reads every agent in the cataloguing report. Classifies each as formal binding or assistive. Assistive agents get status *Not applicable*. Formal binding agents are checked against both CHKs. | SPEC |
| HI-04 | AC-04 | Static inspection only. Runs zero onboarding services and zero AI agents. | SPEC |
| HI-05 | AC-05 | Modifies zero existing files. Writes new files only inside the output folder. | SPEC + H4 |
| HI-06 | AC-06 | Gives CHK-01 and CHK-02 each one result (Present, Absent, Not determined, Not applicable) using the aggregate rule. | SPEC |
| HI-07 | AC-07 | Overall status is **Compliant** when at least one formal binding decision exists and both checks are Present. | SPEC |
| HI-08 | AC-08 | Creates the output folder if it is missing, then writes both reports there. | SPEC |
| HI-09 | AC-09 | Writes one `.json` and one `.md` with the same prefix `gdpr_human_involvement_audit_yyyyMMdd_HHmmss`, identical data, the scan ID, and status *Completed* (happy path: zero warnings). | SPEC + H6 |
| HI-10 | AC-10 | Finishes within 300.00 s of its own start, regardless of how long cataloguing took. The 300 s covers report writing. | SPEC + H7 |

### 2.2 Other outcomes

| ID | Spec | Criterion (our words) | Status |
|---|---|---|---|
| HI-11 | AC-11 | Zero formal binding decisions: count = 0, CHK-01 and CHK-02 = Not applicable, overall = Compliant, fixed informational notice, both reports written. | SPEC |
| HI-12 | AC-12 | Cataloguing report lists zero agents: still checks code for decisions and writes both reports with 0 agents assessed. | SPEC |
| HI-13 | AC-13 | Cataloguing exited **without** a report: runs in standalone fallback, adds warning *Missing cataloguing report*, status *Completed with warnings*. | SPEC + H1 |
| HI-14 | AC-14 | Cataloguing report exists but cannot be parsed: standalone fallback, warning *Malformed cataloguing report* with its path, status *Completed with warnings*. | SPEC |
| HI-15 | AC-15 | Manual start with no report path: new scan ID, standalone mode, both reports written. | SPEC |
| HI-16 | AC-16 | CHK-01 Absent on any decision → overall **Non-compliant**. | SPEC |
| HI-17 | AC-17 | CHK-02 Absent on any decision → overall **Non-compliant**. | SPEC |
| HI-18 | AC-18 | No Absent but at least one Not determined → overall **Not determined**. | SPEC |
| HI-19 | AC-19 | Evidence too weak for one check → that check is Not determined, warning *Incomplete static evidence* with the check ID, other checks still evaluated. | SPEC + H2 |
| HI-20 | AC-20 | Unreadable file: skip it, warning *Unreadable file* with path, keep going. | SPEC |
| HI-21 | AC-21 | Malformed file: skip it, warning *Malformed file* with path, keep going. | SPEC |
| HI-22 | AC-22 | Earlier reports and cataloguing reports in the output folder are never changed. New pair gets a new prefix. | SPEC + H5 |

### 2.3 Validations and errors

| ID | Spec | Criterion (our words) | Status |
|---|---|---|---|
| HI-23 | AC-23 | Not triggered (no hand-off, no manual start): reads zero files, writes zero files. | SPEC |
| HI-24 | AC-24 | Target folder does not exist: abort at once, write nothing. | SPEC |
| HI-25 | AC-25 | Target folder cannot be read: abort at once, write nothing. | SPEC |
| HI-26 | AC-26 | Output folder cannot be written: abort after inspection, write no partial files, leave PseudoClient unchanged. | SPEC + H3 |
| HI-27 | AC-27 | Passes 300 s: stop cleanly, write no partial files, release the lock. | SPEC |
| HI-28 | AC-28 | Second start while one is running: reject it. The running one finishes and writes exactly one pair. | SPEC + H4 |
| HI-29 | AC-29 | JSON write fails: remove any partial output, write nothing, report *Failed to write the JSON report*. | SPEC |
| HI-30 | AC-30 | Markdown write fails: remove any partial output, write nothing, report *Failed to write the Markdown report*. | SPEC |

---

## 3. Data contract (fields)

Fields come from the spec's §3.1–§3.5 and are fixed. Names follow the existing camelCase JSON style.
**No fields may be added** (AGENTS.md). Each section maps to a separate model, separate from the cataloguing report.

| Group | Key fields | Status |
|---|---|---|
| Input | trigger mode, scan ID, cataloguing report path (optional), target codebase, output folder (default `reports/`) | SPEC |
| Summary | report title, scan ID, timestamp, file prefix, target identifier, linkage mode (*Used cataloguing report* / *Standalone fallback*), cataloguing reference, scan status, duration (2 dp, max 300.00), agents assessed, formal binding count, overall status, warning count, informational notice | SPEC |
| Check | check ID, name, scope covered, result, source file evidence, finding summary | SPEC |
| Agent | agent ID, name, source file, decision classification (*Formal binding decision* / *Assistive non-binding action* / *Not determined*), human involvement status, finding summary | SPEC |
| Warning | WARN-NNN, category (five values), source file, affected check ID, message | SPEC |

---

## 4. Open items

- Ratification of rulings **H1–H9** (`open-questions.md`).
- Exit codes: follow the existing scheme (O1) unless ruled otherwise.
