"""Deny by default (AC-003, TH-02). The route inventory guards future routes."""

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.main import app

HEALTH = "/api/v1/health"


def test_route_inventory_is_known() -> None:
    # Any new route, router or mount fails here. When it does, add an anonymous-denial
    # test for it before changing this list. Included routers and mounts are not
    # APIRoute, so they appear by type name and cannot slip through.
    found = [
        (r.path, sorted(r.methods or [])) if isinstance(r, APIRoute) else (type(r).__name__, [])
        for r in app.routes
    ]
    # Anonymous denial for each is in test_auth_gate.py.
    assert found == [
        (HEALTH, ["GET"]),
        ("/api/v1/auth/login", ["GET"]),
        ("/api/v1/auth/callback", ["GET"]),
        ("/api/v1/auth/session", ["GET"]),
        ("/api/v1/auth/logout", ["POST"]),
    ]


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json", "/api/v1/openapi.json"])
def test_api_docs_are_not_exposed(path: str) -> None:
    assert (app.docs_url, app.redoc_url, app.openapi_url) == (None, None, None)
    assert TestClient(app).get(path).status_code == 401  # unknown paths are denied too


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_public_health_accepts_no_writes(method: str) -> None:
    # A write without the app's Origin is refused before routing.
    assert TestClient(app).request(method, HEALTH).status_code == 403


def test_api_responses_are_no_store() -> None:
    response = TestClient(app).get(HEALTH)
    assert response.headers.get("cache-control") == "no-store"
