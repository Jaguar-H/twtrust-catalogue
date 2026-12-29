# Acceptance Criteria & Message Catalog — TWTrust AI Cataloguing Agent v1.0

Phase: 2 Planning · Owner: PM · Status: **aligned to the pasted specification v1.0**
Source: TWTrust AI cataloguing agent | Version 1.0 | Confidential | Copyright 2026 Thoughtworks

**This file is the canonical contract.** It restates the specification without adding
requirements. Where the specification is internally inconsistent, the ruling is recorded in
`open-questions.md` and marked `[RULING]` here.

Legend: **SPEC** = taken directly from the pasted document · **RULING** = the document does not
state it, or states it two ways; our decision, awaiting ratification · **INFERRED** = a value
derived by pattern from the specification's own examples.

---

## 1. Scope statement

On-demand, read-only scan of the PseudoClient codebase producing paired, timestamped
JSON and Markdown audit reports. Triggered by activation setting **or** activation command.
**No execution of scanned code.** An LLM reader is the default and may only emit values whose
supporting span is verifiable in the source text; `--no-llm` is the deterministic offline
fallback (ADR-002). Neither reader changes the report contract. Writes only new files inside the
configured output folder.

---

## 2. Acceptance criteria (AC-01 … AC-24)

### 2.1 Basic path

| AC | Title | Then (abbreviated, SPEC) | Type |
|---|---|---|---|
| AC-01 | Trigger scan via activation setting | Setting enabled → scan initiates; start timestamp recorded as `dd/MM/yyyy HH:mm:ss` | Info |
| AC-02 | Trigger scan via activation command | Command → scan initiates; start timestamp recorded as `dd/MM/yyyy HH:mm:ss` | Info |
| AC-03 | Inspect codebase statically for agent definitions | Traverse source code, config files, prompt files, agent definitions; identify every declared AI agent definition; extract each available field from §3.3 | — |
| AC-04 | Prevent execution of agents during scan | Static inspection only; **zero** PseudoClient AI agents executed during the scan | — |
| AC-05 | Preserve read-only integrity | Modifies zero existing source/config/prompt/agent-definition files; writes new files **exclusively inside the configured output folder** | — |
| AC-06 | Create missing output folder | Create configured output folder automatically (when parent is writable); write reports inside it | — |
| AC-07 | Generate matched timestamped reports | One `.json` + one `.md` in the output folder; **same** `agent_catalogue_audit_yyyyMMdd_HHmmss` prefix; **identical data** for §3.2 and §3.3 fields; status `Completed` | Info |
| AC-08 | Complete standard scan within 5 minutes | Finish inspection **and** write both reports within `300.00` s of the scan start timestamp; recorded duration does not exceed `300.00` | — |

Note `[SPEC]`: AC-07's "identical data" requirement is the JSON/Markdown parity criterion.
AC-08 is the duration criterion. They are distinct.

### 2.2 Alternate paths

| AC | Title | Then (abbreviated, SPEC) | Type |
|---|---|---|---|
| AC-09 | Reports when zero agents discovered | Write both reports; `totalAgentsDiscovered = 0`; status `Completed`; `informationalNotice` = the zero-agent text | Info |
| AC-10 | Agent name missing | Value `Not determined`; warning `Incomplete agent details`, relative location, `affectedAttribute = Agent name`; status `Completed with warnings`; scanning continues | Warning |
| AC-11 | Agent scope missing | Value `Not determined`; same category; `affectedAttribute = Scope`; continues | Warning |
| AC-12 | Data consumed missing | Value `Not determined`; same category; `affectedAttribute = Data consumed`; continues | Warning |
| AC-13 | Output missing | Value `Not determined`; same category; `affectedAttribute = Output`; continues | Warning |
| AC-14 | Unreadable source file | Skip without aborting; `Unreadable file` warning with relative location; continue remaining files; status `Completed with warnings` | Warning |
| AC-15 | Malformed source file | Skip without aborting; `Malformed file` warning with relative location; continue remaining valid files; status `Completed with warnings` | Warning |
| AC-16 | Retain prior reports | Previous report files remain unmodified; new pair saved under the **new** timestamp prefix | Info |

### 2.3 Validations

| AC | Title | Then (abbreviated, SPEC) | Type |
|---|---|---|---|
| AC-17 | Inactive when setting disabled | Setting disabled **and** no activation command → agent inactive; reads **zero** codebase files; creates **zero** report files | Validation |
| AC-18 | Target location missing | Abort immediately on attempting to start inspection; zero JSON, zero Markdown | Error |
| AC-19 | Target lacks read access | Abort immediately on attempting to start inspection; zero JSON, zero Markdown | Error |
| AC-20 | Output folder write denied | **Inspection completes first**; on attempting to save, abort without partial files; existing codebase unmodified | Error |
| AC-21 | Duration exceeds 5 minutes | Terminate cleanly; zero partial JSON/MD; **release the concurrency lock** so a later scan can start | Error |
| AC-22 | Concurrent scan | Reject the second attempt; the running scan continues uninterrupted and produces **exactly one** pair | Error |
| AC-23 | JSON write fails | Abort report generation; **remove any incomplete output file created during the failed run** so zero partial files remain | Error |
| AC-24 | Markdown write fails | Abort report generation; remove incomplete files from that run so zero partial files remain | Error |

`[RULING]` **AC-20 timing is load-bearing.** The Given clause places write-permission discovery
*after* static inspection ("A cataloguing scan completes static inspection… The agent attempts
to save…"). Therefore the output-writability check belongs to the reporting step, not to start-up
preflight. Start-up checks cover AC-18/AC-19 only. This also means an unwritable output folder
costs a full scan before failing — faithful to the spec, and documented as a trade-off.

---

## 3. Field list §3.1 — Activation inputs (SPEC)

| Field | Type | Optionality | Notes |
|---|---|---|---|
| Activation setting | Boolean indicator | Optional | Synonym: Configuration flag. **Default: disabled** |
| Activation command | Command instruction | Optional | Alternative explicit trigger; runs **one** on-demand scan |
| Target codebase location | Path text | **Mandatory** | Root folder path of the PseudoClient codebase |
| Output folder | Path text | **Mandatory** (default `reports/`) | Default: `reports/` inside the PseudoClient repository |

`[RULING]` There is **no identifier input field** in §3.1, yet §3.2 requires a mandatory
`targetCodebaseIdentifier`. Ruling: derive it from the target root's directory name by default
(e.g. `/srv/pseudoclient-eu-bank` → `pseudoclient-eu-bank`), overridable by CLI flag. The report
never leaves it blank. Recorded as Q-M2.

`[RULING]` "Activation setting enabled" is a *permission* to scan, not a daemon. Enabling it does
not start background work; it makes a programmatic/API invocation permissible. The explicit
command (AC-02) is the CLI. With the setting disabled, only the explicit command may scan
(AC-17). Recorded as Q-M3.

---

## 4. Field list §3.2 — Audit report summary (SPEC)

| Field | JSON key | Type | Optionality | Notes |
|---|---|---|---|---|
| Report title | `reportTitle` | Text | Mandatory | Fixed: `PseudoClient AI agent catalogue audit report` |
| Scan timestamp | `scanTimestamp` | Timestamp | Mandatory | `dd/MM/yyyy HH:mm:ss` |
| Report file name prefix | `reportFileNamePrefix` | Alphanumeric | Mandatory | `agent_catalogue_audit_yyyyMMdd_HHmmss`; extensions `.json`, `.md` |
| Target codebase identifier | `targetCodebaseIdentifier` | Text | Mandatory | See Q-M2 |
| Scan status | `scanStatus` | Single value | Mandatory | `Completed` \| `Completed with warnings` |
| Scan duration (seconds) | `scanDurationSeconds` | Decimal | Mandatory | Two decimals (e.g. `14.32`); **maximum `300.00`** |
| Total agents discovered | `totalAgentsDiscovered` | Whole number | Mandatory | `0` when none found |
| Warning count | `warningCount` | Whole number | Mandatory | |
| Informational notice | `informationalNotice` | Text | Optional | **Populated only when `totalAgentsDiscovered == 0`** |

---

## 5. Field list §3.3 — Agent catalogue record (SPEC)

| Field | JSON key | Type | Optionality | Notes |
|---|---|---|---|---|
| Unique agent identifier | `uniqueAgentIdentifier` | Alphanumeric | Mandatory | `PC-AGT-NNN` (e.g. `PC-AGT-001`) |
| Agent name | `agentName` | Text | Mandatory | `Not determined` when unavailable |
| Scope | `scope` | Multi-line text | Mandatory | `Not determined` when unavailable |
| Data consumed | `dataConsumed` | Multi-line text | Mandatory | `Not determined` when unavailable |
| Output | `output` | Multi-line text | Mandatory | `Not determined` when unavailable |
| Source file location | `sourceFileLocation` | Path text | Mandatory | **Relative path within the PseudoClient codebase** |
| Scan timestamp | `scanTimestamp` | Timestamp | Mandatory | `dd/MM/yyyy HH:mm:ss` |

`[RULING]` Every agent row repeats the same scan instant as the report (`scanTimestamp`), never
a per-file mtime.

---

## 6. Field list §3.4 — Scan warning record (SPEC)

| Field | JSON key | Type | Optionality | Notes |
|---|---|---|---|---|
| Warning identifier | `warningIdentifier` | Alphanumeric | Mandatory | `WARN-NNN` |
| Warning category | `warningCategory` | Single value | Mandatory | `Unreadable file` \| `Malformed file` \| `Incomplete agent details` |
| Source file location | `sourceFileLocation` | Path text | Mandatory | **Relative path** to the affected file |
| Affected attribute | `affectedAttribute` | Text | Optional | Populated for `Incomplete agent details` only: `Agent name`, `Scope`, `Data consumed`, `Output` |
| Warning message | `warningMessage` | Text | Mandatory | See §7 — the document specifies these only in its §4.2 example |

---

## 7. Messages

### 7.1 AC-level messages (SPEC, verbatim — UI and back-end are distinct families)

| AC | UI message | Back-end message |
|---|---|---|
| AC-01 | `AI cataloguing scan started.` | — |
| AC-02 | `AI cataloguing scan started.` | — |
| AC-07 | `AI cataloguing scan completed. JSON and Markdown audit reports generated.` | — |
| AC-09 | `No AI agents were discovered in the PseudoClient codebase during the scan.` | — |
| AC-10 | `Agent name was not determined statically for one or more agents. Recorded as Not determined.` | `Missing agent name recorded as Not determined.` |
| AC-11 | `Agent scope was not determined statically for one or more agents. Recorded as Not determined.` | `Missing agent scope recorded as Not determined.` |
| AC-12 | `Data consumed was not determined statically for one or more agents. Recorded as Not determined.` | `Missing data consumed recorded as Not determined.` |
| AC-13 | `Agent output was not determined statically for one or more agents. Recorded as Not determined.` | `Missing agent output recorded as Not determined.` |
| AC-14 | `One or more unreadable files were skipped. Review warning details in the audit report.` | `Unreadable file skipped during static scan.` |
| AC-15 | `One or more malformed files were skipped. Review warning details in the audit report.` | `Malformed file skipped during static scan.` |
| AC-16 | `AI cataloguing scan completed. JSON and Markdown audit reports generated.` | — |
| AC-18 | `The target codebase location does not exist. Verify the codebase path and retry.` | `Target codebase path not found.` |
| AC-19 | `Read access to the target codebase location is denied. Grant read permission and retry.` | `Target codebase read permission denied.` |
| AC-20 | `Write access to the configured output folder is denied. No audit reports were generated.` | `Output folder write permission denied.` |
| AC-21 | `The scan exceeded the 5-minute time limit and stopped without generating partial reports.` | `Static scan timed out after 300 seconds.` |
| AC-22 | `Another AI cataloguing scan is already running. Wait until completion before retrying.` | `Concurrent cataloguing scan attempt blocked.` |
| AC-23 | `Failed to write the JSON audit report. No partial reports were saved.` | `JSON report write failed; partial outputs removed.` |
| AC-24 | `Failed to write the Markdown audit report. No partial reports were saved.` | `Markdown report write failed; partial outputs removed.` |

Deduplication `[RULING]`: warnings AC-10…15 emit their UI line **at most once per run**, in the
order listed, regardless of how many files/agents were affected. The per-file/per-agent detail
lives only in the report's `warnings[]`.

### 7.2 `warningMessage` values (the report field)

`[RULING]` The ACs never state what goes in `warningMessage`; only the §4.2 example does, for
two of the six cases. The example text is therefore adopted as canonical and extended by pattern.

| Category | Affected attribute | `warningMessage` | Provenance |
|---|---|---|---|
| Incomplete agent details | Agent name | `Agent name was not extracted statically and was recorded as Not determined.` | INFERRED by pattern |
| Incomplete agent details | Scope | `Agent scope was not extracted statically and was recorded as Not determined.` | INFERRED by pattern |
| Incomplete agent details | Data consumed | `Data consumed was not extracted statically and was recorded as Not determined.` | INFERRED by pattern |
| Incomplete agent details | Output | `Agent output was not extracted statically and was recorded as Not determined.` | **SPEC** (§4.2) |
| Unreadable file | *(empty)* | `File could not be read statically and was skipped.` | INFERRED by pattern |
| Malformed file | *(empty)* | `Malformed syntax prevented static parsing; file was skipped.` | **SPEC** (§4.2) |

Rationale for not using the AC "Back-end:" strings here: those are labelled back-end
(diagnostic/log) messages and the ACs never route them into the report field. Two families,
two purposes. Recorded as Q-M1 — this is the single most important ruling to ratify, because it
determines the literal contents of every warning row.

Also `[SPEC]` via §4.2: `affectedAttribute` is the **empty string** for `Unreadable file` and
`Malformed file`, and the Markdown cell renders empty (not `(none)`, not `-`).

---

## 8. JSON contract

Key order, top level:

```
reportTitle, scanTimestamp, reportFileNamePrefix, targetCodebaseIdentifier,
scanStatus, scanDurationSeconds, totalAgentsDiscovered, warningCount,
informationalNotice, agents, warnings
```

`agents[]`: `uniqueAgentIdentifier, agentName, scope, dataConsumed, output, sourceFileLocation, scanTimestamp`
`warnings[]`: `warningIdentifier, warningCategory, sourceFileLocation, affectedAttribute, warningMessage`

Serialization rules:
- `scanDurationSeconds` is a JSON **number** with two decimals (`18.42`), never a string.
- `reportTitle` is the fixed string, exactly.
- `informationalNotice` is `""` whenever agents were found.
- Paths are **relative to the target codebase root**, using forward slashes on every platform.
- UTF-8, no BOM, deterministic key order, `allow_nan=False`.
- IDs are sequential per report from `001`, with no gaps.

The §4.2 excerpt is the reference shape and must match byte-for-byte in a golden test.

## 9. Markdown contract

```markdown
# PseudoClient AI agent catalogue audit report

- Scan timestamp: 28/12/2026 14:30:15
- Report file name prefix: agent_catalogue_audit_20261228_143015
- Target codebase identifier: pseudoclient-eu-bank
- Scan status: Completed with warnings
- Scan duration (seconds): 18.42
- Total agents discovered: 1
- Warning count: 2
- Informational notice: (none)

## Discovered agents

| Unique agent identifier | Agent name | Scope | Data consumed | Output | Source file location | Scan timestamp |
| --- | --- | --- | --- | --- | --- | --- |
| ... |

## Warnings

| Warning identifier | Warning category | Source file location | Affected attribute | Warning message |
| --- | --- | --- | --- | --- |
| ... |
```

Rules from §4.2:
- Separator row is `| --- |` per column (spaces around dashes).
- `Informational notice` renders `(none)` when the field is empty.
- Empty `affectedAttribute` renders as an empty cell.
- Values containing `|` are escaped; newlines in multi-line fields collapse to a single space.
- Trailing newline; no trailing whitespace.

## 10. Constants

| Constant | Value |
|---|---|
| Report title | `PseudoClient AI agent catalogue audit report` |
| Display timestamp | `dd/MM/yyyy HH:mm:ss` |
| Filename timestamp | `yyyyMMdd_HHmmss` |
| Filename prefix | `agent_catalogue_audit_` + filename timestamp |
| Default output folder | `reports/` inside the PseudoClient repository |
| Duration limit | `300.00` s |
| Duration precision | 2 decimals |
| Agent ID | `PC-AGT-\d{3}` |
| Warning ID | `WARN-\d{3}` |
| Not-determined literal | `Not determined` |
