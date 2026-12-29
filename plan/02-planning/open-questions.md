# Rulings & Open Questions

Phase: 2 Planning · Owner: PM · Status: **10 numbered rulings, 2 remaining open**
Basis: the pasted specification v1.0 supersedes every earlier guess in this plan set.

Rule: nothing ambiguous is left to implementation taste. Each item below states what the spec
says, what we do, and why. `RULING` items need ratification; `OPEN` items block a story.

---

## Resolved by the specification (previously guessed)

| Was | Now | Evidence |
|---|---|---|
| AC-08 undefined; assumed JSON/MD parity | **AC-08 = complete standard scan within 300.00 s**; parity belongs to AC-07 | spec §2.1 |
| `sourceFileLocation` absolute | **Relative path within the codebase** for both agents and warnings | §3.3, §3.4 |
| Optional LLM extraction fallback | **Reversed: LLM-first with a mandatory evidence gate.** `--no-llm` is the deterministic fallback; a value is written only if its span is verifiable in the source text, so AC-10…13 hold in both readers | ADR-002, operator decision |
| Output writability checked before scanning | **Checked after inspection**, when saving | AC-20 Given/When |
| Warning message = AC "Back-end:" string | AC back-end strings are diagnostics; `warningMessage` content comes from §4.2 | AC-10…15 vs §4.2 |
| Activation flag semantics unclear | Setting **or** command; disabled + no command ⇒ inactive, zero reads, zero writes | AC-01, AC-02, AC-17 |
| Publishing to GitHub | **Out of scope, local only** (also required: the spec itself is Confidential) | user decision + spec footer |

---

## R1 — `warningMessage` wording (contractual, highest impact)

**Spec conflict.** AC-13 says the back-end message is `Missing agent output recorded as Not
determined.` But §4.2's example report sets `warningMessage` to `Agent output was not extracted
statically and was recorded as Not determined.` Two different strings for one condition.

**Ruling.** The AC strings are *back-end diagnostics* (logs/stderr); the ACs never say they are
written into `warningMessage`. The only specification of `warningMessage` content is §4.2, so
§4.2 wins for the report field. Four of six strings are inferred by pattern from the two the
example gives (see `acceptance-criteria.md` §7.2).

**Consequence.** Every warning row's text is this table, not the AC back-end line. If you prefer
the AC back-end strings in the report, every warning fixture and golden file changes — flip now,
not later.

## R2 — `targetCodebaseIdentifier` has no source

**Spec gap.** §3.2 marks it Mandatory; §3.1 has no input field for it.

**Ruling.** Default to the target root directory name (`/srv/pseudoclient-eu-bank` →
`pseudoclient-eu-bank`), with a CLI override. Never blank, never invented beyond the path.

## R3 — Activation setting is a permission, not a daemon

**Ruling.** Enabling the setting does not start background work. It authorises a
programmatic/API invocation. The explicit command (AC-02) is the CLI. Setting disabled + no
command ⇒ AC-17: agent inactive, zero reads, zero report files. Nothing observes the filesystem
or watches for changes.

## R4 — Zero agents plus warnings

**Spec conflict.** AC-09 sets status `Completed` when zero agents are found; AC-14/15 set
`Completed with warnings` when a file is skipped. Both can be true at once.

**Ruling.** Warnings dominate: status = `Completed with warnings` whenever `warningCount > 0`.
`informationalNotice` is still populated whenever `totalAgentsDiscovered == 0`. AC-09's
`Completed` applies to the zero-agent, zero-warning case (§4.3 example is exactly that).

## R5 — AC-20 forces a late write check

**Ruling.** Start-up preflight covers AC-18/AC-19 only (target existence, root read access).
Output writability, folder creation (AC-06), and the report write all happen after inspection.
Trade-off: an unwritable output folder wastes a full scan before failing. That is what the spec
describes, so it ships that way and is documented in README's known limits.

## R6 — Filename prefix collision (same-second sequential scans)

**Spec assumption.** AC-16 says the next scan "starts at a different timestamp", so collisions
are not contemplated. But a fast scan of a small fixture can start within the same second.

**Ruling.** At scan start, if a report with the computed prefix already exists in the output
folder, wait until the next wall-clock second (bounded ≈2 s) and use that as the start timestamp.
Format stays exactly `agent_catalogue_audit_yyyyMMdd_HHmmss`, `reportFileNamePrefix` equals the
emitted prefix, and `scanTimestamp` stays truthful. If the wait is exhausted (only possible if
another process is writing the same second repeatedly), fail with a usage error rather than break
the documented format or overwrite a file.

Rejected: `_01` suffixes (break the documented prefix format), overwriting (violates AC-16),
reusing the old prefix (violates AC-07's matched-prefix rule).

## R7 — The 300 s budget includes report writing

**Ruling.** AC-08 requires inspection **and** both report writes inside `300.00` s, so the
deadline covers the reporting step, not just traversal. The timer starts at the scan start
instant used for `scanTimestamp`; `scanDurationSeconds` is elapsed time at successful completion,
clamped to `300.00`, and `300.00` exactly on the AC-21 abort path.

This supersedes the earlier design note that ended the deadline before writing.

---

## R8 — LLM-first reading must stay grounded
**Spec tension.** AC-10…13 require `Not determined` whenever an attribute "is unavailable
statically". A model-generated value is not static, so writing it into the report is non-compliant
unless the model is only helping to *find* text that is already there.

**Ruling.** The model is the primary reader. For every field it must return the exact source span
that states the value; the system verifies the span occurs in the file, and only then is the value
written. A proposal that fails is discarded and the AC-10…13 `Not determined` + warning stand.
Static values are never overwritten, no report fields or warning categories are added, and a
per-file model failure degrades that file only. `--no-llm` selects the deterministic offline
extractor with the same schema and gate.

**Consequence.** The report schema and AC semantics are identical in both modes; recall differs,
and only the LLM reader is non-reproducible. An unreachable endpoint aborts the run rather than
silently producing a lower-recall report.

## R9 — Message ordering relative to preflight

**Spec shape.** AC-01/02 attach the started line to initiation; AC-18/19 say the agent "attempts to
start static inspection" and aborts.

**Ruling.** The started line is emitted **after** the activation gate and **before** target
preflight. So a missing-target run prints `AI cataloguing scan started.` and then the error. AC-17
(disabled, no command) prints nothing at all, because no scan was initiated. Warning notices follow
the started line and precede the result line; deduplicated per category.

**Consequence.** stdout expectations in `execution-and-trigger-flow.md` §4.3 are fixed and testable;
changing this ordering changes AC-02's observable behaviour.

## R10 — Exclude catalogue reports from discovery

AC-16 preserves prior reports. To keep them out of later scans, skip the configured
output directory within the target and any file whose entire name matches the
AC-07 timestamped JSON or Markdown naming pattern. Apply both checks before reading
file contents. Other directories named `reports` remain eligible for discovery.

## Still open

### O1 — Exit codes (spec silent)
The spec defines messages and error types but no process exit codes or HTTP statuses.

**Proposed:** success `0`; preflight `2`; concurrent `3`; timeout `4`; report write `5`; usage
`64`. HTTP: 200 / 404·403 / 409 / 504 / 500 / 422. Blocks story 1.1 only in the sense that the
numbers must be written down; any consistent scheme satisfies the spec.

### O2 — Syntax-validation coverage (spike, not a decision)
Which languages `tree-sitter-language-pack` actually supports on Python 3.12 determines what
"Malformed file" can honestly mean. Spike S1 remains; if it under-delivers, the README states the
reduced coverage rather than implying five languages are parsed.

---

## Ratification table

| ID | Ruling | Ratified | Date |
|---|---|---|---|
| R1 | §4.2 `warningMessage` text is canonical | _pending_ | |
| R2 | identifier from target dir name | _pending_ | |
| R3 | setting = permission, command = trigger | _pending_ | |
| R4 | warnings dominate status | _pending_ | |
| R5 | output check after inspection | _pending_ | |
| R6 | wait-for-next-second on prefix collision | _pending_ | |
| R7 | 300 s budget includes writing | _pending_ | |
| R8 | LLM-first reading, evidence-gated; `--no-llm` fallback | ratified by operator | |
| R9 | started line before preflight; silent when inactive | _pending_ | |
| R10 | skip the output directory and timestamped catalogue reports | ratified by operator | 2026-12-29 |
| O1 | exit/HTTP scheme | _pending_ | |
| O2 | treesitter coverage | _spike_ | |

## Content discovery [RULING]

Preserve path matches and supplement them with local source pattern checks in both
modes. Include Go and Rust in source discovery. A signal selects a file for the
reader and does not establish an agent or verify any field.

---

# GDPR Human Involvement Agent — rulings (H1–H9)

Scope: `human-involvement-acceptance-criteria.md`. Same status vocabulary as R1–R10. All are
**pending ratification** until the operator marks them.

## H1 — Hand-off runs on every cataloguing exit
HI-13 needs the agent to run even when cataloguing wrote no report. **Ruling:** the orchestrator
calls the human-involvement agent after cataloguing ends on every path (success, error, timeout),
passing the scan ID. It never runs inside cataloguing's own lock.

## H2 — Evidence gate applies to every check result
A **Present** or **Absent** result needs a file span that can be verified in the source. Otherwise
the result is **Not determined** and an *Incomplete static evidence* warning is written. Same
rule as R8 and AGENTS.md.

## H3 — Separate models and writer
Use new report models and a new renderer. The cataloguing schema, renderer and tests are not
touched. Partial output is removed on any write failure (HI-26, HI-29, HI-30).

## H4 — Own lock, kept outside the target
The human-involvement agent has its own lock, separate from cataloguing's. The lock file sits in
the system temp folder, keyed by the target path, so nothing is written into PseudoClient. The lock
is released on success, failure and timeout (HI-27, HI-28).

## H5 — Discovery skips both report families
Extend R10: skip the output folder and any file named like either report family
(`agent_catalogue_audit_*` and `gdpr_human_involvement_audit_*`) before reading it. Without this,
the agent would read its own earlier reports.

## H6 — Warnings dominate status
Same as R4: status is *Completed with warnings* whenever the warning count is above zero. HI-09
describes only the zero-warning case.

## H7 — The 300 s budget includes writing
Same as R7. The timer covers inspection and report writing.

## H8 — Target identifier from the folder name
Same as R2: identifier = target folder name, with a CLI override.

## H9 — Formal binding classification method
**Ratified by operator (2026-12-29): deterministic reader first.** The LLM-first reader (option A
below) is parked and is not built in the first delivery.

Options considered:
- **A (parked):** LLM-first reading, evidence-gated, with a deterministic fallback, as cataloguing does.
- **B (chosen for first delivery):** deterministic rules only. Simpler and fully offline, but may miss
  decisions that have no obvious keyword. The README must state this limit.

## H10 — Scan instance identifier
**Ratified by operator (2026-12-29): the system generates the scan instance identifier for the first
cataloguing scan.** The cataloguing run and the human-involvement run that follows it share that
identifier. The wiring layer creates it. The cataloguing report schema is not changed (no field added).
