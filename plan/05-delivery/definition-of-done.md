# Definition of Done — twtrust-catalogue v1.0

Phase: 6 Delivery · Owner: Dev + QA · Local only

## 1. Functional

- [ ] `twtrust-catalogue --help` exits 0 with no configuration and no network.
- [ ] `twtrust-catalogue scan --target tests/fixtures/complete-scan --output <tmp>` produces
      exactly one `.json` and one `.md`.
- [ ] Both reports parse and agree field-by-field (AC-07).
- [ ] JSON keys match `acceptance-criteria.md` §8 exactly, same order, no extras.
- [ ] Markdown follows §4, including the `(none)` rule and empty-table rule.
- [ ] IDs are `PC-AGT-001`… and `WARN-001`…, sequential and gap-free per report.
- [ ] Missing attributes read exactly `Not determined` with the right warning per attribute.
- [ ] Re-running does not touch the previous pair (hash + mtime).
- [ ] Output folder is created when missing; never created on a preflight failure.

## 2. Safety

- [ ] Lock keyed to the target; second concurrent scan rejected with the catalog message.
- [ ] Lock released on success, preflight failure, timeout, write failure, and unhandled error.
- [ ] Timeout path yields zero report artifacts and an immediately acquirable lock.
- [ ] Write-failure paths yield zero artifacts and zero `.tmp` files; prior runs intact.
- [ ] Target tree hashes identical before and after every scan (AC-05).
- [ ] No `import`/`exec`/`eval` of target content anywhere in `core/`.
- [ ] Preflight creates nothing.

## 3. Architecture

- [ ] No `typer`, `fastapi`, `uvicorn`, or provider SDK import in `core/**` — enforced by `ast`
      test, including guarded imports.
- [ ] Nothing outside `frontdoors/` imports `frontdoors/api.py`.
- [ ] Base install and CLI work with `fastapi` uninstalled; the CLI also works with no model
      endpoint reachable by passing `--no-llm`.
- [ ] No `.github/`, no `Dockerfile`/`docker-compose`, no deployment manifest, no `0.0.0.0`.

## 3a. LLM-first reader

- [ ] The model is the default reader; `--no-llm` is the deterministic fallback.
- [ ] An ungrounded model proposal never reaches the report; the field stays `Not determined` with
      its warning.
- [ ] A grounded value is never overwritten.
- [ ] An unreachable endpoint aborts before inspection and names `--no-llm`.
- [ ] No key or payload is logged; README carries the data-egress and non-reproducibility warnings.

## 4. Quality

- [ ] `./scripts/check.sh` green: `ruff check .`, `ruff format --check .`, `pytest -q`, hygiene.
- [ ] All 24 ACs mapped in `verification-plan.md` with an existing test.
- [ ] Three spot mutations were tried; each broke a test (recorded in story 8.2).
- [ ] Suite passes twice consecutively and under shuffled order.
- [ ] No test depends on the wall clock, network, or filesystem ordering.

## 5. Repository hygiene

- [ ] `.gitignore` covers venv, caches, `.env`, `*.tmp`, `reports/`.
- [ ] `.env.example` has placeholders only.
- [ ] No secrets, keys, tokens, client source, or client specification documents.
- [ ] `git remote -v` empty; `git log` unchanged by this work.
- [ ] Nothing staged or committed without an explicit user instruction.

## 6. Documentation

- [ ] README: install, usage, architecture, extras, AC matrix, known limits, local-only notice.
- [ ] AGENTS.md: boundary rule, message rule, read-only rule, test commands, no-commit rule.
- [ ] PLAN.md: one-screen summary pointing at `plan/`.
- [ ] Known limits state: residual dual-write window, daemon-thread timeout residual, heuristic
      detection, localhost-only API, local-only project.

## 7. Explicitly not done (scope, not gaps)

- Publishing to GitHub, remotes, tags, releases.
- Any CI service configuration.
- Serving or deploying the API door.
- A UI.
- Database/history/incremental scanning.
