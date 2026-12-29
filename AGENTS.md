# AGENTS.md

Guidance for agents working in this repository.

## Standing rules

- **Never commit, amend, rebase, push or rewrite history** unless the user
  explicitly asks. This repository has no remote and is not published.
- No GitHub repository, no workflow files, no container or deployment artifacts.
- Do not add real PseudoClient source, client documents, `.env` files, API keys,
  or specification text. Use synthetic fixtures under `tests/fixtures/`.
- Do not weaken the evidence gate. A model value that is not verifiable in the
  scanned file must become `Not determined` with a warning.

## Boundaries

- `src/twtrust_catalogue/core/` is framework-free: no `typer`, `fastapi`,
  `urllib`, `socket`, model vendor SDK, or `twtrust_catalogue.llm` import.
- The orchestrator never builds a network client. `app.py` wires the reader.
- The report schema is fixed by the specification. Do not add fields.

## Commands

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
./scripts/check.sh
.venv/bin/twtrust-catalogue scan --target tests/fixtures/complete-scan --no-llm
```

## When changing behaviour

1. Check `plan/02-planning/acceptance-criteria.md` first; it is the contract.
2. If the specification is silent or inconsistent, record a ruling in
   `plan/02-planning/open-questions.md` instead of deciding silently.
3. Add or update a test that fails when the behaviour is removed.
4. Keep `README.md` known limits accurate.
