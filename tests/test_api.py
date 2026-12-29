"""Localhost-only HTTP stub: mounted by the caller, never served by the package."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from twtrust_catalogue.frontdoors import api  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.include_router(api.router)
    return TestClient(app)


def test_loopback_request_produces_a_report(client, fixture_tree, tmp_path):
    target = fixture_tree("complete-scan")
    response = client.post(
        "/api/v1/catalogue-scan",
        json={"target": str(target), "output": str(tmp_path / "out"), "useLlm": False},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["report"]["totalAgentsDiscovered"] == 3
    assert body["jsonPath"].endswith(".json")
    assert body["markdownPath"].endswith(".md")


def test_missing_target_maps_to_404(client, tmp_path):
    response = client.post(
        "/api/v1/catalogue-scan",
        json={"target": str(tmp_path / "absent"), "output": str(tmp_path / "out")},
    )
    assert response.status_code == 404


def test_non_loopback_client_is_rejected():
    request = SimpleNamespace(client=SimpleNamespace(host="10.1.2.3"))
    with pytest.raises(HTTPException) as excinfo:
        api._require_loopback(request)
    assert excinfo.value.status_code == 403


def test_loopback_client_is_allowed():
    api._require_loopback(SimpleNamespace(client=SimpleNamespace(host="127.0.0.1")))
