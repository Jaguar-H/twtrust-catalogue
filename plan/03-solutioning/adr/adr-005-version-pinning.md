# ADR-005 — Dependency versions resolved, never guessed

Status: Accepted · Date: 2026-12-28 · Phase: 3

## Context
The original brief forbids hallucinated pins. The build interpreter is `python3.12` (present);
`python3` on this machine is 3.15, which is newer than most wheels and must not define success.
`uv` is absent. The implementation adds a constraint that shapes the dependency set: the model
client is stdlib `urllib`, so no vendor SDK is pinned at all.

## Decision
1. `python3.12 -m venv .venv`.
2. Resolve, then pin what resolved:
   ```bash
   .venv/bin/python -m pip install --upgrade pip
   .venv/bin/python -m pip install typer pydantic filelock pyyaml \
       tree-sitter-language-pack pytest ruff
   .venv/bin/python -m pip freeze
   ```
3. `pyproject.toml` records `>=` bounds matching resolved majors; exact resolved versions are
   captured in a lock file or comment block. No `==` for a version never installed.
4. A dependency that will not resolve on 3.12 is a spike outcome, not a reason to invent a
   version. `tree-sitter-language-pack` has the documented fallback (spike S1).
5. `[api]` (`fastapi`, `uvicorn`) is resolved separately; if not installed it stays declarative.
6. There is no vendor SDK dependency; the model client is stdlib HTTP.
7. Gate: `pip install -e ".[dev]"` succeeds and `twtrust-catalogue --help` exits 0 on 3.12.

## Consequences
- Reproducible environment; nothing aspirational in packaging metadata.
- If treesitter under-delivers, "Malformed file" coverage is narrowed and documented rather than
  faked.
- Python 3.11 stays out of any documented matrix until it exists locally (O2-adjacent).
