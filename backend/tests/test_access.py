"""There is no sign-in. These guard what remains: the route list and the request rules."""

import asyncio

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from starlette.types import Message

from app.main import app, create_app
from tests.helpers import ORIGIN, make_settings

HEALTH = "/api/v1/health"
PROBE = "/api/v1/_probe"


def probe_app(**overrides: object) -> tuple[FastAPI, list[str]]:
    """The real app plus a route added later, which the rules must cover without extra work."""
    probed, calls = create_app(make_settings(**overrides)), []

    @probed.get(PROBE)
    @probed.post(PROBE)
    def probe() -> dict[str, bool]:
        calls.append("called")
        return {"reached": True}

    return probed, calls


def test_route_inventory_is_known() -> None:
    # Every route is open to anyone who can reach the app. A new route, router or mount
    # fails here, so that adding one is deliberate.
    found = [
        (r.path, sorted(r.methods or [])) if isinstance(r, APIRoute) else (type(r).__name__, [])
        for r in app.routes
    ]
    assert found == [
        (HEALTH, ["GET"]),
        ("/api/v1/targets", ["GET"]),
        ("/api/v1/targets", ["PUT"]),
        ("/api/v1/days/{day}", ["GET"]),
        ("/api/v1/days/{day}/day-type", ["PUT"]),
        ("/api/v1/meals", ["POST"]),
        ("/api/v1/meals/{meal_id}", ["GET"]),
        ("/api/v1/meals/{meal_id}", ["PUT"]),
        ("/api/v1/meals/{meal_id}/rating", ["PUT"]),
        ("/api/v1/meals/{meal_id}", ["DELETE"]),
        ("/api/v1/days/{day}/meals", ["GET"]),
        ("/api/v1/calendar/{month}", ["GET"]),
        ("/api/v1/export", ["GET"]),
        ("/api/v1/saved-foods", ["GET"]),
        ("/api/v1/saved-foods", ["POST"]),
        ("/api/v1/progress", ["GET"]),
        ("/api/v1/weights", ["GET"]),
        ("/api/v1/weights/{day}", ["PUT"]),
        ("/api/v1/estimates", ["POST"]),
        ("/api/v1/estimates/photo", ["POST"]),
        ("/api/v1/ai-usage", ["GET"]),
    ]


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json", "/api/v1/openapi.json"])
def test_api_docs_are_not_exposed(path: str) -> None:
    assert (app.docs_url, app.redoc_url, app.openapi_url) == (None, None, None)
    assert TestClient(app).get(path).status_code == 404


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_api_responses_are_no_store(method: str) -> None:
    probed, _ = probe_app()
    response = TestClient(probed).request(method, PROBE, headers={"Origin": ORIGIN})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_a_write_without_an_origin_is_refused_before_routing(method: str) -> None:
    assert TestClient(app).request(method, HEALTH).status_code == 403


@pytest.mark.parametrize(
    "origins",
    [
        [],
        ["null"],
        ["https://evil.example"],
        [f"{ORIGIN}/"],
        [f"{ORIGIN}.evil.example"],
        ["https://localhost:5173"],
        [ORIGIN, "https://evil.example"],
    ],
)
def test_writes_need_the_exact_origin(origins: list[str]) -> None:
    probed, calls = probe_app()

    response = TestClient(probed).post(PROBE, headers=[("Origin", origin) for origin in origins])

    assert response.status_code == 403
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["code"] == "origin_not_allowed"
    assert set(response.json()) == {"status", "title", "code", "errors", "request_id"}
    assert calls == []


def test_without_app_origin_every_write_is_refused() -> None:
    probed, calls = probe_app(app_origin=None)
    assert TestClient(probed).post(PROBE, headers={"Origin": ORIGIN}).status_code == 403
    assert calls == []


def test_refused_requests_never_read_the_body() -> None:
    probed, calls = probe_app()
    sent: list[Message] = []

    async def receive() -> Message:
        raise AssertionError("the body was read")

    async def send(message: Message) -> None:
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "method": "POST",
        "scheme": "http",
        "path": PROBE,
        "query_string": b"",
        "headers": [(b"origin", b"https://evil.example"), (b"content-length", b"1000000")],
    }
    asyncio.run(probed(scope, receive, send))

    assert sent[0]["status"] == 403
    assert calls == []


def test_websockets_are_refused() -> None:
    sent: list[Message] = []

    async def receive() -> Message:
        return {"type": "websocket.connect"}

    async def send(message: Message) -> None:
        sent.append(message)

    scope = {"type": "websocket", "path": PROBE, "headers": []}
    asyncio.run(create_app(make_settings())(scope, receive, send))
    assert sent == [{"type": "websocket.close", "code": 1008}]


def test_errors_never_leak_details_or_echo_input() -> None:
    probed = create_app(make_settings())

    @probed.get("/api/v1/_boom")
    def boom() -> None:
        raise ValueError("canary-internal-detail")

    @probed.get("/api/v1/_number")
    def number(n: int) -> int:
        return n

    client = TestClient(probed, raise_server_exceptions=False)
    crashed = client.get("/api/v1/_boom")
    invalid = client.get("/api/v1/_number?n=canary-input")

    assert (crashed.status_code, crashed.json()["code"]) == (500, "internal_error")
    assert crashed.headers["cache-control"] == "no-store"
    assert (invalid.status_code, invalid.json()["errors"][0]["field"]) == (422, "query.n")
    assert "canary" not in crashed.text + invalid.text


@pytest.mark.parametrize(
    ("env", "origin"),
    [
        ("production", "http://localhost:5173"),
        ("development", "http://example.com"),
        ("development", "ftp://localhost"),
        ("development", "https://example.com/app"),
        ("development", "https://user@example.com"),
        ("development", "example.com"),
    ],
)
def test_unsafe_origins_stop_startup_without_printing_secrets(env: str, origin: str) -> None:
    with pytest.raises(ValueError) as error:
        make_settings(app_env=env, app_origin=origin, ai_provider_key="canary-key")
    assert "canary" not in str(error.value)


def test_another_time_zone_stops_startup() -> None:
    with pytest.raises(ValueError, match="app_tz"):
        make_settings(app_tz="Europe/London")


def test_origin_is_normalised() -> None:
    assert make_settings(app_origin="https://Example.COM/").app_origin == "https://example.com"
