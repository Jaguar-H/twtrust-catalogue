# PRD — TWTrust AI Cataloguing Agent v1.0 (implementation: `twtrust-catalogue`)

Phase: 2 Planning · Owner: PM · Status: **aligned to specification v1.0**
Contract: `acceptance-criteria.md` (canonical) · Rulings: `open-questions.md`

---

## 1. Summary

An on-demand, read-only static scanner that inventories AI agent definitions in the PseudoClient
codebase and writes a matched pair of timestamped audit reports (`.json` + `.md`) into a
configured output folder. One core, two front doors: a Typer CLI (complete) and a FastAPI router
stub (present, unmounted, never served off-host).

**LLM-first reading, grounded in the source.** A model reads each candidate document and answers
with a value plus the exact span that states it; the system verifies that span before the value can
reach a report. `--no-llm` switches to a deterministic offline extractor. No scanned code is ever
executed (ADR-002).

## 2. Principles (derived from the spec)

1. **Static only.** Analysis never runs PseudoClient agents (AC-04).
2. **Read-only evidence.** Existing files are never modified (AC-05).
3. **Prove or say `Not determined`.** Never infer a value the code does not state (AC-10…13).
4. **Paired reports.** One model, two renderings, identical data (AC-07).
5. **Fail without residue.** No partial reports on any abort path (AC-18…24).
6. **Exact text.** UI and back-end strings are reproduced verbatim from the spec.

## 3. Inputs (§3.1)

| Input | Required | Default | Notes |
|---|---|---|---|
| Activation setting | Optional | **disabled** | Permission to scan; not a daemon (R3) |
| Activation command | Optional | — | One on-demand scan (the CLI `scan` command) |
| Target codebase location | Mandatory | — | Root of the codebase |
| Output folder | Mandatory | `reports/` in the repo | Created when missing and parent writable (AC-06) |

Implementation convenience (not a spec field): optional target-identifier override (R2).

## 4. Functional requirements

### FR-1 Report contract
- **FR-1.1** Both reports render from one `AuditReport` instance; identical data (AC-07).
- **FR-1.2** Keys and order exactly per `acceptance-criteria.md` §8; no extras.
- **FR-1.3** Markdown exactly per §9, including the `| --- |` separator style, `(none)` for an
  empty informational notice, and empty cells for absent affected attributes.
- **FR-1.4** `scanDurationSeconds` is a number with two decimals, never above `300.00`.
- **FR-1.5** `informationalNotice` is populated **only** when `totalAgentsDiscovered == 0`.
- **FR-1.6** IDs are `PC-AGT-NNN` and `WARN-NNN`, sequential per report from `001`, no gaps.
- **FR-1.7** Every agent row repeats the report's scan timestamp.
- **FR-1.8** `sourceFileLocation` is a path relative to the target root, forward slashes.

### FR-2 Inspection (AC-03, AC-04)
- **FR-2.1** Traverse source code, configuration files, prompt files, and agent definitions.
- **FR-2.2** Identify every **declared** agent definition; extract every available §3.3 field.
- **FR-2.3** Extraction is static: text, structure, and configuration only.
- **FR-2.4** Zero agents are executed, imported, or otherwise evaluated (AC-04).
- **FR-2.5** Deterministic traversal order so identifiers are stable across identical runs.

### FR-3 Catalogue records (AC-10…13)
- **FR-3.1** Missing name, scope, data consumed, or output → literal `Not determined`.
- **FR-3.2** Each missing attribute yields one `Incomplete agent details` warning naming that
  attribute, with the affected file's relative location.
- **FR-3.3** Scanning continues; status becomes `Completed with warnings`.
- **FR-3.4** Warning text per `acceptance-criteria.md` §7.2 (R1).
- **FR-3.5** LLM-first reading (ADR-002): the model reads each candidate document and returns,
  per field, a value plus the exact source span that states it.
- **FR-3.6** Evidence gate: a value is written only if its span occurs in the file and the value
  occurs in that span or the file. A rejected proposal leaves `Not determined` + warning.
- **FR-3.7** `--no-llm` selects the deterministic offline extractor: same schema, same gate,
  lower recall, byte-reproducible output.
- **FR-3.8** An unreachable model endpoint aborts before inspection and names `--no-llm`; it never
  silently produces a lower-recall report.

### FR-4 Resilience (AC-14, AC-15)
- **FR-4.1** Unreadable file → `Unreadable file` warning, skip, continue.
- **FR-4.2** Malformed file → `Malformed file` warning, skip, continue.
- **FR-4.3** Neither aborts the scan; both set `Completed with warnings`.
- **FR-4.4** Async is not used to hide blocking work; the timeout is real (see FR-6).

### FR-5 Output handling (AC-05, AC-06, AC-16, AC-20, AC-23, AC-24)
- **FR-5.1** Write new files **only** inside the configured output folder.
- **FR-5.2** Create the output folder if missing, when its parent is writable.
- **FR-5.3** Never modify or overwrite a prior report (AC-16).
- **FR-5.4** Output writability is judged at save time, after inspection (R5, AC-20).
- **FR-5.5** Any write failure removes everything created by that run; zero partial files.
- **FR-5.6** Report pair shares one prefix; commit order and rollback per ADR-003.

### FR-6 Guards (AC-08, AC-21, AC-22)
- **FR-6.1** One scan at a time per target; a second attempt is rejected while the first
  continues and produces exactly one pair (AC-22).
- **FR-6.2** The whole run — inspection **and** report writing — must finish within `300.00` s
  (AC-08, R7).
- **FR-6.3** On exceeding the limit: terminate cleanly, zero partial files, release the lock
  (AC-21).
- **FR-6.4** Recorded duration never exceeds `300.00`.

### FR-7 Activation and validations (AC-01, AC-02, AC-17…AC-19)
- **FR-7.1** Explicit command triggers a scan and records the start timestamp (AC-02).
- **FR-7.2** Activation setting enabled authorises a scan (AC-01); disabled with no command means
  inactive with zero reads and zero writes (AC-17).
- **FR-7.3** Target missing → abort before inspection, zero reports (AC-18).
- **FR-7.4** Target root unreadable → abort before inspection, zero reports (AC-19).

### FR-8 Front doors
- **FR-8.1** CLI: `twtrust-catalogue scan --target <path> [--output <path>] [--identifier <id>]
  [--no-llm] [--debug]` with `--debug` for tracebacks only.
- **FR-8.2** CLI prints: started line → each present warning notice at most once, in spec order →
  completion or zero-agent line → both report paths.
- **FR-8.3** Non-zero exit on every error, with the spec's UI message and no traceback.
- **FR-8.4** `POST /api/v1/catalogue-scan` router wraps the same orchestrator; maps errors to
  status codes. It is **not mounted** and no server entrypoint is shipped.
- **FR-8.5** `core/` imports neither `typer` nor `fastapi`; base install works without them.

### FR-9 Packaging & docs
- **FR-9.1** src-layout, entrypoint `twtrust-catalogue`, extras `[api]`, `[polyglot]`, `[dev]`.
- **FR-9.2** README (install, usage, architecture, AC matrix, known limits, LLM data-egress
  warning), AGENTS.md, PLAN.md pointer, `.env.example` with placeholder provider/key variables and
  no values.
- **FR-9.3** Local quality gate `scripts/check.sh`; no CI workflow, no remote.

## 5. Non-functional requirements

| ID | Requirement | Verification |
|---|---|---|
| NFR-1 | Read-only: file hashes identical before/after | hash tree test (AC-05) |
| NFR-2 | Zero execution of target code | no import/exec/eval/subprocess in core; test asserts |
| NFR-3 | Exactly one network path: the configured model endpoint. `--no-llm` removes all egress | no socket use with `--no-llm`; key from env only; endpoint defaults to loopback |
| NFR-4 | `core/` free of front-door and provider imports | AST boundary test |
| NFR-5 | Deterministic output for identical input and clock | double-run diff |
| NFR-6 | Abort within the 300 s budget plus negligible grace | mocked-clock test |
| NFR-7 | Errors carry UI text, back-end text, exit code, HTTP status | contract test |
| NFR-8 | Confidentiality: no client material, no spec text committed | hygiene scan + review |
| NFR-9 | No off-host bind, no deployment artifacts | repo hygiene test |

## 6. Milestones

| M | Content | Exit |
|---|---|---|
| M0 | venv (3.12), packaging skeleton, spike S1 | editable install works |
| M1 | Contract + guards (E1, E2) | AC-17…22 unit tests green |
| M2 | Inspection + records (E3, E4) | AC-03…05, 10…15 green |
| M3 | Reporter + orchestrator (E5, E6) | AC-06…09, 16, 21, 23, 24 green |
| M4 | Front doors (E7) | AC-01, 02 green end-to-end |
| M5 | Quality + docs (E8) | `scripts/check.sh` green |
| M6 | Local hand-off (E9) | DoD met, nothing committed |

## 7. Release criteria

All 24 ACs have a failing-capable test; `scripts/check.sh` green on 3.12; boundary and hygiene
tests green; no confidential material present. Release is **local**: nothing committed, pushed,
published, or served.

## 8. Out of scope

UI, ungrounded LLM generation (a model value that is not verifiable in source is never written),
network access other than the configured model endpoint, incremental or historical scanning,
multi-target batches,
database persistence, deployment/serving, any Git remote.
