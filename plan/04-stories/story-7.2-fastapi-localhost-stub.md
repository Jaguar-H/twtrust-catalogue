# Story 7.2 — FastAPI router stub (Door 2, localhost-only)

Status: Draft · Epic: E7 · Depends on: 6.1 · ACs: none (proves the door pattern)

## Story
As a future UI author, I want a route that already wraps the orchestrator, so adding the door
later changes no core file — while nothing is actually served in v1.

## Acceptance criteria
- [ ] `frontdoors/api.py` exposes `router = APIRouter()` with
      `POST /api/v1/catalogue-scan`.
- [ ] The request model mirrors the CLI options; the response returns both paths, counts, and
      status.
- [ ] Domain errors map to `exc.http_status` with `detail=exc.ui_message`.
- [ ] Importing `twtrust_catalogue.core` and running the CLI work with `fastapi` **not installed**.
- [ ] Nothing imports `frontdoors.api` from `core` or `cli`.
- [ ] **No server entrypoint is shipped:** no `uvicorn.run`, no `__main__`, no Dockerfile, no
      compose file, no `0.0.0.0` bind anywhere. A grep test asserts this.
- [ ] `TestClient` tests run only when the `[api]` extra is installed; otherwise the module skips
      with a reason.

## Tasks
1. Implement the router with a thin request/response mapping.
2. Add `pytest.importorskip("fastapi")` in the API test module.
3. Add a repository-level test asserting no deployment artifacts exist
      (`.github/workflows`, `Dockerfile`, `docker-compose*.yml`) and no `0.0.0.0` literal.
4. Update the boundary test to allow `fastapi` **only** in `frontdoors/api.py`.

## Dev notes
- This is a stub with intent, not a service. Do not add auth, CORS, logging middleware, or OpenAPI
  polish; each would be scaffolding for a deployment that is explicitly out of scope.
- If someone later wants a UI, they mount this router themselves on loopback; that is documented
  in README, not implemented here.
- Keep the request model separate from `ScanConfig` only where types differ (JSON vs paths).

## Definition of done
Boundary test still green; base install works with `fastapi` absent; no-server test passes.

## Dev agent record
_pending_

## QA results
_pending_
