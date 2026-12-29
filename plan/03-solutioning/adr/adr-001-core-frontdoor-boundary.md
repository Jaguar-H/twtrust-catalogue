# ADR-001 — Core/Front-door boundary with optional dependencies

Status: Accepted · Date: 2026-12-28 · Phase: 3

## Context
Two access paths (CLI now, HTTP later) over one scanner. The brief forbids `typer` and
`fastapi` inside `core/`, and wants the API door pluggable with zero core changes.

## Decision
1. `core/` depends only on stdlib + `pydantic`, `filelock`, `pyyaml`, and optionally the
   treesitter pack.
2. `frontdoors/` may import `core/`; `core/` never imports `frontdoors/`.
3. Provider SDKs are never imported at module scope in `core/`; the LLM client is injected
   through a protocol so the import lives in the enabling code path.
4. `frontdoors/api.py` holds the only `fastapi` import; nothing imports `frontdoors/api.py`
   from `core` or `cli`, so the base install works without the `[api]` extra.
5. Enforcement is a real test, not a convention: `test_architecture_boundary.py` parses
   every `core/**/*.py` with `ast`, collects `Import`/`ImportFrom` nodes, and asserts no
   `typer`, `fastapi`, `uvicorn`, or provider SDK name appears (including `try/except
   ImportError` guarded imports — a guard inside core is still a violation).

## Consequences
- Adding the API later touches only `frontdoors/`.
- The boundary test fails loudly on a stray editor auto-import, which is the point.
- Slight duplication in front-door argument mapping is accepted over a shared "common"
  module that would blur the layering.
