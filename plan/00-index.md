# twtrust-catalogue — BMAD Plan Index

Status: **Implemented — v1.0 code complete, local gate green, nothing committed**
Last updated: 2026-12-28
Source documents: TWTrust AI cataloguing agent **specification v1.0** (pasted, Confidential,
Copyright 2026 Thoughtworks) and the earlier `gemini-code-1798459305283.md` PLAN.md draft.

This folder is the BMAD working set for building and verifying `twtrust-catalogue`,
the TWTrust AI Cataloguing Agent v1.0. It replaces the single-file PLAN.md draft with
phased artifacts, each with an owner and an approval gate.

---

## 1. BMAD phase map

| Phase | Agent | Artifact | Gate |
|---|---|---|---|
| 1. Analysis | Analyst | `01-analysis/product-brief.md`, `01-analysis/technical-research.md` | Brief approved |
| 2. Planning | PM | `02-planning/prd.md`, `02-planning/acceptance-criteria.md`, `02-planning/open-questions.md` | PRD + AC traceability signed off |
| 3. Solutioning | Architect | `03-solutioning/architecture.md`, `03-solutioning/adr/*`, `03-solutioning/epics.md` | Architecture approved |
| 4. Solutioning | Scrum Master | `04-stories/story-*.md` | Stories ready |
| 5. Implementation | Dev + QA | story files (dev agent record + QA results) | Green per story |
| 6. Delivery | Dev | `05-delivery/*` | Definition of Done |

UX phase: **intentionally skipped**. The only human-facing surface in v1 is a CLI, and
the second door is an unexposed router stub. No UX spec is produced rather than a
speculative one.

---

## 2. Delivery constraint: local only, no remote

The source draft ended with creating a **private GitHub repo** via `gh repo create`.
**That is cut entirely from the plan** (decision 2026-12-28): there is no GitHub repo, no
remote, no push, no CI badge, no release, and no deployment of any door.

Consequences applied throughout this plan set:

1. No `gh repo create`, no `git remote add`, no `git push`, no tags, no releases.
2. `.github/workflows/ci.yml` is **not** created. With no remote it would be inert
   decoration; the gate is a local script (`scripts/check.sh`) instead. See story 8.3.
3. The API door is a **localhost-only** router stub: it must never be exposed, containerised
   or deployed, and v1 ships no server entrypoint, no Dockerfile, and no tunnel/proxy config.
4. v1 ends when: work complete, `scripts/check.sh` green, changes left in the working tree.

**Standing rule:** do not run `git commit`, `git push`, `gh repo create`, or any history
rewrite without an explicit instruction from the user. Repository identity (owner, name,
visibility) is moot — see the resolved repo-identity row in `02-planning/open-questions.md`.

---

## 3. Verified environment (2026-12-28)

| Check | Result |
|---|---|
| `python3` | 3.15.3 — too new for some dependency wheels; not the build interpreter |
| `python3.12` | present at `/opt/homebrew/bin/python3.12` — **build interpreter** |
| `python3.14` | present — not used |
| Python 3.11 | **absent** — CI matrix cannot be verified locally |
| `uv` | absent — use `python3.12 -m venv .venv` + `pip` |
| `git` | 2.45.2 |
| `gh` | 2.106.0, **not authenticated** |
| `workspace/twtrust-catalogue` | does not exist — greenfield |

---

## 4. Folder map

```text
plan/
├── 00-index.md                     <- this file
├── 01-analysis/
│   ├── product-brief.md
│   └── technical-research.md
├── 02-planning/
│   ├── prd.md
│   ├── acceptance-criteria.md      <- canonical AC + message catalog
│   └── open-questions.md
├── 03-solutioning/
│   ├── architecture.md
│   ├── execution-and-trigger-flow.md  <- how it is triggered + ordered runtime flow
│   ├── epics.md
│   └── adr/
│       ├── adr-001-core-frontdoor-boundary.md
│       ├── adr-002-llm-first-evidence-gate.md
│       ├── adr-003-atomic-dual-report-write.md
│       ├── adr-004-timeout-and-lock-lifecycle.md
│       └── adr-005-version-pinning.md
├── 04-stories/
│   └── story-{epic}.{n}-*.md       <- 25 stories, E1..E9
└── 05-delivery/
    ├── definition-of-done.md
    ├── verification-plan.md        <- AC -> test file -> method matrix
    └── local-delivery.md           <- local only; no remote, no publish, no serve
```

The resulting repository uses `plan/` at its root, so this tree stays the durable record
of how the build was specified.

---

## 5. Non-negotiables carried forward

1. **Read-only guarantee.** No `import`, `eval`, `exec`, or execution of anything inside a
   scanned target repository. Static reads only.
2. **Confidentiality.** No API keys, no `.env`, no real PseudoClient source, no client
   specification documents in the repository. Synthetic fixtures only. The spec text itself is
   Confidential and stays out of the repo.
3. **No partial reports.** Every failure and timeout path leaves zero incomplete
   `.json`, `.md`, `.tmp`, or rolled-back artifacts in the output folder.
4. **Exact strings.** UI and back-end messages are contractual. They live in one module
   and are never re-typed at a call site.
5. **No guessed pins.** Versions come from a real resolve in the build environment.
6. **Architecture boundary.** `src/twtrust_catalogue/core/` never imports `typer`, `fastapi`, or a
   provider SDK, directly or transitively.
7. **LLM-first, evidence-gated.** The model is the default reader but may only emit values whose
   supporting span occurs in the scanned file, so AC-10…13 hold in both readers. `--no-llm` is the
   deterministic fallback.

---

## 6. Current blockers and decisions needed

See `02-planning/open-questions.md`. The spec has resolved most earlier guesses; what remains:

| # | Item | Blocks | Status |
|---|---|---|---|
| R1 | `warningMessage` text conflict (§4.2 example vs AC back-end lines) | 1.1, 4.2, 5.2 | ruling proposed |
| R2 | `targetCodebaseIdentifier` has no input field | 1.2, 6.1 | ruling proposed |
| R3 | Activation setting = permission, not daemon | 1.2 | ruling proposed |
| R4 | Zero agents + warnings → status | 6.1 | ruling proposed |
| R5 | AC-20 check happens after inspection | 2.2, 5.1 | ruling proposed |
| R6 | Same-second prefix collision | 5.1 | ruling proposed |
| R7 | 300 s budget includes report writing | 6.2 | ruling proposed |
| R8 | LLM-first reading, evidence-gated | 4.3, 7.1 | ratified by operator |
| R9 | started line printed before preflight | 7.1 | ruling proposed |
| O1 | Exit-code / HTTP scheme | 1.1 | open (any consistent scheme) |
| O2 | Treesitter coverage on 3.12 | 3.3 | spike S1 |
| O3 | Repo identity (owner/name/visibility) | nothing | resolved: no repo, local only |

---

## 12. As-built status

| Area | State |
|---|---|
| E1 contract (messages, config, ids, models) | implemented, tested |
| E2 guards (lock, preflight) | implemented, tested |
| E3 inspection (walker, ruleset, syntax, unreadable) | implemented, tested |
| E4 records (LLM-first reader, gate, `Not determined`) | implemented, tested with a fake client |
| E5 reporting (folder, prefix, renderers, atomic write) | implemented, tested |
| E6 orchestration (pipeline, deadline) | implemented, tested |
| E7 front doors (CLI, API stub) | implemented, tested |
| E8 quality (fixtures, suite, gate, docs) | implemented |
| E9 local hand-off | done: repo initialised, **no commit, no remote** |

Deviations from the original plan, all recorded above: the LLM is the *primary* reader rather than
an opt-in assist (ADR-002), and its client is stdlib HTTP rather than a vendor SDK. The static
extractor survives as the `--no-llm` fallback.

Verification: `./scripts/check.sh` → ruff clean, 80 tests passing, hygiene pass.
