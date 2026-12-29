# Story 8.3 — Local quality gate (`scripts/check.sh`)

Status: Draft · Epic: E8 · Depends on: 8.2, Q8 · ACs: gate for all

## Story
As the person running this locally, I want one command that proves the project is healthy, so I
do not have to remember the invocation — and I do not need a CI service to get a signal.

## Acceptance criteria
- [ ] `scripts/check.sh` runs, in order: `ruff check .`, `ruff format --check .`, `pytest -q`,
      and the repository-hygiene test (secrets/deployment-artifact scan).
- [ ] It fails fast with a non-zero exit on the first failing step and prints which step failed.
- [ ] It uses the local `.venv` interpreter explicitly; no dependency on an activated shell.
- [ ] It works with no network and no GitHub authentication.
- [ ] **No `.github/workflows/` file is created** (no remote exists; an inert workflow is noise).
- [ ] Runtime under a minute on the fixture-scale suite.

## Tasks
1. Write the script with `set -euo pipefail`, coloured-but-optional output, and a `--fix` mode
      limited to `ruff --fix`/`ruff format`.
2. Add a hygiene step: grep for `api_key`, `secret`, `password`, `token`, `BEGIN .*PRIVATE KEY`,
      `.env` files, and `0.0.0.0`, excluding obvious false positives in docs and in the
      `.env.example` placeholder names.
3. Document the single command in README and AGENTS.md.
4. While here: note whether a second interpreter is worth adding later (Q8), and record the
      decision rather than adding an unverified matrix.

## Dev notes
- The source plan wanted `ci.yml` on 3.11 + 3.12. With publishing out of scope, a workflow file
  would never run; a local script is the honest equivalent and is what QA actually executes.
- Keep the hygiene scan intentionally simple and deterministic; it is a tripwire, not a scanner.
- Do not let `--fix` run inside the default path; formatting churn during verification obscures
  real failures.

## Definition of done
`./scripts/check.sh` green from a clean shell; failing step is clearly attributed.

## Dev agent record
_pending_

## QA results
_pending_
