# Product Brief — twtrust-catalogue

Phase: 1 Analysis · Owner: Analyst · Status: **draft for approval**

---

## 1. Problem

An organisation running a codebase called *PseudoClient* has no reliable inventory of the
AI agents embedded in it. Agents are declared implicitly: a directory name here, a
prompt template there, an SDK import somewhere else. Nobody can answer, quickly and
repeatably:

- How many AI agents exist in this codebase?
- What does each consume, what does it produce, and where does it live?
- Which agent definitions are incomplete and therefore untrustworthy?
- Which files could not be inspected, and why?

Today this is answered by manual reading, which is slow, subjective, and not auditable.
The auditor needs an artifact they can attach to a report and diff between releases.

## 2. Users and jobs

| User | Job to be done | Surface |
|---|---|---|
| Internal auditor / reviewer | Run a scan, attach the generated JSON + Markdown as audit evidence | CLI (`twtrust-catalogue scan`) |
| Future product operator | Trigger the same scan from a UI button, no CLI knowledge | HTTP route (stub in v1) |
| Future maintainers / AI agents | Extend detection rules and extraction without violating layer boundaries | `rules/` + `core/` |

## 3. What v1 must deliver

1. A **pure-Python core** that walks a target directory read-only and identifies
   AI-agent definitions across Python, TypeScript/JavaScript, Java and C#.
2. **Deterministic extraction** of agent name, scope, data consumed, output, and source
   location — with an honest `Not determined` for anything not provable statically.
3. **Two identical reports** from one in-memory model: a machine-readable `.json` and a
   human-readable `.md`, written atomically, never overwriting a prior run.
4. **Hard safety rails**: cross-process lock, 300.00-second ceiling, preflight checks,
   zero partial artifacts on any failure path.
5. **Two front doors over one core**: a Typer CLI (fully functional) and a FastAPI router
   stub (present, unexposed, no new core coupling).
6. **Exact user-facing text**, because the messages are part of the product contract.

## 4. Explicitly out of scope for v1

- Any UI beyond the CLI.
- Any network access other than the configured model endpoint. The LLM reader is the default and
  may only emit source-verifiable values; `--no-llm` removes egress entirely (ADR-002).
- Executing, importing, containerising, or sandboxing the scanned codebase.
- Fixing or modifying the scanned codebase in any way.
- Multi-target batches, incremental/resumable scans, historical diffing.
- **Creating or pushing any Git remote, GitHub repository, release, or tag.** Local only.
- Serving or deploying either front door. The API stub is never bound to a public interface.
- Persisting findings to a database or service.

## 5. Constraints inherited from the brief

| ID | Constraint |
|---|---|
| C1 | Read-only: never import, `eval`, `exec`, or run scanned code |
| C2 | Confidentiality: no keys, `.env`, real PseudoClient source, or client specs in the repo |
| C3 | Synthetic fixtures only, in `tests/fixtures/` |
| C4 | 300.00-second hard ceiling; duration reported to 2 dp, never exceeding 300.00 |
| C5 | Failure paths produce zero partial `.json` / `.md` / `.tmp` files |
| C6 | `core/` imports neither `typer` nor `fastapi` |
| C7 | Dependency versions resolved from the environment, never guessed |
| C8 | No commits or remote actions without explicit user instruction |
| C9 | The LLM reader may only emit values whose span is verifiable in the source text; `--no-llm` is the offline mode |
| C10 | Enabling assist sends file text externally: documented EU/confidentiality warning, key from env only, no payload logging |

## 6. Definition of success

- `twtrust-catalogue --help` and `twtrust-catalogue scan` work from an editable install
  with no extra setup beyond `pip install -e ".[dev]"`.
- A scan of a synthetic polyglot fixture produces two reports whose content agrees
  exactly, with stable identifiers (`PC-AGT-001`, `WARN-001`, …).
- All 24 acceptance criteria are covered by an automated test that can fail.
- `ruff check .` and `pytest` are green on the build interpreter.
- The repository contains no secrets and no client-confidential material.

## 7. Top risks

| Risk | Consequence | Mitigation |
|---|---|---|
| Spec/internal inconsistency (message wording, AC-20 timing, AC-09 vs AC-14 status) | Building the wrong behaviour | Rulings R1–R8 resolved before code |
| "Atomic" two-file write overpromised | Unexplainable orphan report in an audit | Explicit protocol + rollback + honest residual-window note (ADR-003) |
| Timeout cannot interrupt a blocking walk | AC-21 testable only with mocks | Worker-thread deadline design (ADR-004) |
| Heuristic detection over/under-reports | Credibility loss with auditors | Rules in data (`rules/agent_patterns.yaml`), warnings over silent omission |
| Treesitter dependency weight/portability | Install friction, CI breakage | Optional degradation path, pinned from real resolve |
| Scope creep into UI or publish | v1 never lands | Both explicitly out of scope above |
