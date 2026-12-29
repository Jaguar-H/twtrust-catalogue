# Epics & Story Backlog — TWTrust AI Cataloguing Agent v1.0

Phase: 3 Solutioning · Owner: Scrum Master · Status: **ready once R1–R7 and O1 are ratified**
Stories: `04-stories/story-<epic>.<n>-*.md` · 25 stories

---

## Epic map

| Epic | Title | Stories | ACs | Depends on |
|---|---|---|---|---|
| E1 | Contract | 1.1, 1.2, 1.3, 1.4 | AC-01, 02, 17 (inputs); AC-07 (enabler) | — |
| E2 | Guards | 2.1, 2.2 | AC-18, 19, 22 | E1 |
| E3 | Inspection | 3.1, 3.2, 3.3, 3.4 | AC-03, 04, 05, 14, 15 | E1 |
| E4 | Catalogue records | 4.1, 4.2, 4.3 | AC-03, 10, 11, 12, 13 | E3 |
| E5 | Reporting | 5.1, 5.2, 5.3 | AC-06, 07, 16, 20, 23, 24 | E1 |
| E6 | Orchestration | 6.1, 6.2 | AC-07, 08, 09, 21 | E2, E4, E5 |
| E7 | Front doors | 7.1, 7.2 | AC-01, 02, 16 | E6 |
| E8 | Quality & docs | 8.1, 8.2, 8.3, 8.4 | all (verification) | E1–E7 |
| E9 | Local hand-off | 9.1 | DoD | E8 |

Runtime sequencing and the trigger model are specified in
`execution-and-trigger-flow.md` — implement against that, not against intuition.

Every AC-01…AC-24 has a home:

```
AC-01, AC-02   E1 (inputs) + E7 (CLI trigger)
AC-03          E3.1 walker + E4.1 extraction
AC-04          E3.1 (no execution) + NFR-2 test
AC-05          E3.1 (hash integrity) + E5 (write confinement)
AC-06          E5.1
AC-07          E5.2 (parity) + E6.1 (status, paired write)
AC-08          E6.2 (duration ≤ 300.00)
AC-09          E4.2 / E6.1 (zero agents) + E7.1 (notice)
AC-10…13       E4.2
AC-14          E3.4
AC-15          E3.3
AC-16          E5.1 + E7.1 (completion notice)
AC-17          E1.2
AC-18, AC-19   E2.2
AC-20          E5.1
AC-21, AC-22   E2.1 (lock) + E6.2 (deadline)
AC-23, AC-24   E5.3
```

## E1 — Contract

| Story | Title | ACs | Notes |
|---|---|---|---|
| 1.1 | Message catalog (UI, back-end, warningMessage) | AC-18…24, AC-01/07/09 | Three families, one module; R1 |
| 1.2 | `ScanConfig` + activation setting/command | AC-01, 02, 17 | §3.1 fields; `use_llm` defaults off |
| 1.3 | IDs and timestamps | support | display + prefix formats, injectable clock |
| 1.4 | Report models and camelCase serialization | AC-07 enabler | derived counts, relative paths |

**Exit:** contract tests green; zero IO in these modules.

## E2 — Guards

| Story | Title | ACs | Notes |
|---|---|---|---|
| 2.1 | Target-keyed non-blocking lock | AC-22 | `finally` release, temp-dir lockfile |
| 2.2 | Target preflight | AC-18, 19 | **Target only**; output check is E5.1 (R5) |

**Exit:** AC-18/19/22 green; refusals create nothing.

## E3 — Inspection

| Story | Title | ACs | Notes |
|---|---|---|---|
| 3.1 | Read-only deterministic walker | AC-03, 04, 05 | relative paths, sorted, no execution |
| 3.2 | Ruleset loader | AC-03 enabler | data-driven patterns |
| 3.3 | Syntax validation → `Malformed file` | AC-15 | spike-gated coverage |
| 3.4 | Unreadable files → `Unreadable file` | AC-14 | injected failure + optional chmod |

**Exit:** AC-03/04/05/14/15 green; hash-integrity proof.

## E4 — Catalogue records

| Story | Title | ACs | Notes |
|---|---|---|---|
| 4.1 | Static field extraction | AC-03 | precedence config → docstring → symbol → comment |
| 4.2 | `Not determined` + incomplete warnings | AC-10…13 | warningMessage per §7.2 |
| 4.3 | LLM-first reader with evidence gate | — (must not change AC outcomes) | default reader, `--no-llm` fallback, fake client in tests |

**Exit:** a deliberately vague fixture yields `Not determined` and exactly four warnings, no guesses,
with assist both off and on-and-unavailable.

## E5 — Reporting

| Story | Title | ACs | Notes |
|---|---|---|---|
| 5.1 | Output folder, prefix, no-overwrite, AC-20 | AC-06, 16, 20 | late write check (R5), second-wait (R6) |
| 5.2 | JSON + Markdown from one model | AC-07 | golden match to spec §4.2 |
| 5.3 | Atomic pair write with rollback | AC-23, 24 | tracked-path cleanup only |

**Exit:** AC-06/07/16/20/23/24 green; prior pair byte-identical after a failed rerun.

## E6 — Orchestration

| Story | Title | ACs | Notes |
|---|---|---|---|
| 6.1 | Pipeline and status derivation | AC-07, 09 | warnings dominate status (R4) |
| 6.2 | Deadline spanning inspection + reporting | AC-08, 21 | R7; lock release on abort |

**Exit:** duration recorded ≤ `300.00`; timeout leaves zero files and a free lock.

## E7 — Front doors

| Story | Title | ACs | Notes |
|---|---|---|---|
| 7.1 | Typer CLI | AC-01, 02, 07, 09, 16 | deduplicated notices, exact text, exit codes |
| 7.2 | FastAPI router stub | — | unmounted, localhost-only, import-guarded |

**Exit:** `CliRunner` covers success and every error code; CLI works without `fastapi`.

## E8 — Quality & docs

| Story | Title | ACs | Notes |
|---|---|---|---|
| 8.1 | Synthetic fixtures | support | complete / incomplete / zero / malformed / unreadable |
| 8.2 | Full AC suite + boundary + hygiene | AC-01…24 | fail-if-removed |
| 8.3 | Local gate `scripts/check.sh` | gate | no CI file |
| 8.4 | README, AGENTS, PLAN, `.env.example` | gate | known limits, confidentiality |

## E9 — Local hand-off

| Story | Title | ACs | Notes |
|---|---|---|---|
| 9.1 | Verification and uncommitted hand-off | DoD | no commit, no remote, no push |

---

## Definition of ready (per story)

1. ACs cited by ID from `acceptance-criteria.md`.
2. Rulings R1–R7 and O1 resolved where relevant.
3. Consumed interfaces exist or are stubbed in-story.
4. Test approach named (unit / component / CLI / mocked).

## Definition of done (per story)

1. Code in `src/twtrust_catalogue/` with no boundary violation.
2. Test that fails if the behaviour is removed.
3. `scripts/check.sh` green on `python3.12`.
4. No new dependency without a resolved version.
5. Story file updated with dev agent record and QA result.
