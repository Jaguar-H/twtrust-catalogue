# Story 8.4 — Documentation set

Status: Draft · Epic: E8 · Depends on: E1–E7 · ACs: gate for all

## Story
As a future maintainer or agent, I want the install steps, the architecture rule, the AC matrix,
and the known limits written down, so I can extend this without breaking its promises.

## Acceptance criteria
- [ ] `README.md`: purpose, install (`python3.12 -m venv`, `pip install -e ".[dev]"`), CLI usage
      with a real example, architecture sketch, extras (`llm`, `api`), AC coverage matrix,
      **known limits** (residual write window, daemon-thread timeout residual, heuristic
      detection, localhost-only API, local-only project).
- [ ] `AGENTS.md`: layer rule, exact-message rule, read-only rule, test commands, fixtures policy,
      confidentiality reminders, and the no-remote/no-commit rule.
- [ ] `PLAN.md`: short summary pointing at `plan/` rather than duplicating it.
- [ ] `.env.example`: placeholders only — provider name, key variable, and nothing else; no
      values, no endpoints, no keys.
- [ ] README states that the LLM reader is the default, that it sends file text to the configured
      endpoint (loopback by default), that `--no-llm` is the offline deterministic mode, and that
      LLM-driven runs are not byte-reproducible.
- [ ] `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.env`,
      `*.tmp`, `reports/`, build artifacts.
- [ ] No document claims a capability that the code or the spike did not deliver.

## Tasks
1. Write the docs after the suite is green, so the matrix reflects reality.
2. Include the exact expected output shape of a scan so users can sanity-check theirs.
3. Add a "what this does not do" section listing scope exclusions, including publishing.
4. Keep PLAN.md to one screen; the depth lives in `plan/`.

## Dev notes
- The AC matrix is the doc most likely to rot; generate it by hand once, then reference the test
  file names so a reader can verify.
- Do not include real client names, internal identifiers, or screenshots of real output.
- `.env.example` must use placeholders only and make clear the key is optional for a local server.

## Definition of done
A new reader can install, run a scan, and understand the limits without asking anything.

## Dev agent record
_pending_

## QA results
_pending_
