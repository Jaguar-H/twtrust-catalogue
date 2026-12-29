"""FastAPI router stub - present, unmounted, loopback only (T3).

The package ships no server: no ``uvicorn.run``, no Dockerfile, no proxy config,
no wildcard bind address. A local operator may mount this router in their own app
and call it from the same machine. Any non-loopback client is rejected.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from ..app import run_scan
from ..core.config import ScanConfig
from ..core.exceptions import CatalogueError

router = APIRouter(tags=["catalogue"])

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}


class ScanRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    target: str = Field(..., description="Root folder of the codebase to catalogue.")
    output: str | None = None
    identifier: str | None = None
    use_llm: bool = Field(True, alias="useLlm")


def _require_loopback(request: Request) -> None:
    host = request.client.host if request.client else ""
    if host not in LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail="This endpoint is loopback only.")


@router.post("/api/v1/catalogue-scan")
def catalogue_scan(payload: ScanRequest, request: Request) -> dict:
    _require_loopback(request)
    try:
        # Built inside the try: reading the key file can fail, and that is a
        # configuration error (503), not an unhandled 500.
        config = ScanConfig(
            target=Path(payload.target),
            output=Path(payload.output) if payload.output else None,
            identifier=payload.identifier,
            activation_setting=True,
            activation_command=True,
            use_llm=payload.use_llm,
        )
        result = run_scan(config)
    except CatalogueError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.ui_message) from exc
    if result is None:  # pragma: no cover - always active here
        raise HTTPException(status_code=409, detail="The scan was not activated.")
    return {
        "jsonPath": str(result.json_path),
        "markdownPath": str(result.markdown_path),
        "report": result.report.to_json_obj(),
    }
