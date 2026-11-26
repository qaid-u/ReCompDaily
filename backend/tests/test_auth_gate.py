"""Part A: schema, sessions and the deny-by-default gate (AC-003, TH-02)."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from starlette.types import Message

from alembic import command
from app.auth.cli import create_owner
from app.auth.gate import PUBLIC_ROUTES
from app.auth.models import AuthSession, Owner
from app.auth.sessions import (
    LIFETIME,
    create_session,
    find_session_id,
    revoke_all_sessions,
    utcnow,
)
from app.config import Settings
from app.db import Database
from app.main import create_app
from tests.helpers import ORIGIN, make_settings, session_count, with_settings

PROBE = "/api/v1/_probe"
COOKIE = "recomp_session"


def probe_app(settings: Settings) -> tuple[FastAPI, list[str]]:
    """The real app plus a route added later, which must be protected without extra work."""
    app, calls = create_app(settings), []

    @app.get(PROBE)
    @app.post(PROBE)
    def probe() -> dict[str, bool]:
        calls.append("called")
        return {"reached": True}

    return app, calls


def new_session(database: Database, owner_id: uuid.UUID, age: timedelta = timedelta()) -> str:
    with database.session() as db, db.begin():
        return create_session(db, owner_id, utcnow() - age)


def client_for(app: FastAPI, token: str | None = None) -> TestClient:
    client = TestClient(app, base_url=ORIGIN)
    if token is not None:
        client.cookies.set(COOKIE, token)
    return client


def test_only_these_routes_are_public() -> None:
    assert PUBLIC_ROUTES == {
        ("GET", "/api/v1/health"),
        ("POST", "/api/v1/auth/login"),
    }


def test_every_other_route_denies_anonymous(settings: Settings) -> None:
    app, calls = probe_app(settings)
    routes = [
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    ]
    protected = [route for route in routes if route not in PUBLIC_ROUTES]
    assert ("POST", "/api/v1/auth/logout") in protected
    for method, path in protected:
        response = client_for(app).request(method, path, headers={"Origin": ORIGIN})
        assert response.status_code == 401, (method, path)
    assert calls == []


@pytest.mark.parametrize("kind", ["none", "empty", "unknown", "overlong", "expired", "revoked"])
def test_bad_sessions_are_denied(
    settings: Settings, database: Database, owner_id: uuid.UUID, kind: str
) -> None:
    tokens = {"none": None, "empty": "", "unknown": "not-a-real-token", "overlong": "a" * 5000}
    if kind == "expired":
        tokens[kind] = new_session(database, owner_id, age=LIFETIME + timedelta(seconds=1))
    if kind == "revoked":
        tokens[kind] = new_session(database, owner_id)
        with database.session() as db, db.begin():
            assert revoke_all_sessions(db, utcnow()) == 1
    app, calls = probe_app(settings)

    response = client_for(app, tokens[kind]).get(PROBE)

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["code"] == "not_signed_in"
    assert set(response.json()) == {"status", "title", "code", "errors", "request_id"}
    assert calls == []


def test_valid_session_reaches_the_route(
    settings: Settings, database: Database, owner_id: uuid.UUID
) -> None:
    app, calls = probe_app(settings)
    client = client_for(app, new_session(database, owner_id))

    assert client.get(PROBE).json() == {"reached": True}
    posted = client.post(PROBE, headers={"Origin": ORIGIN})
    assert posted.status_code == 200
    assert posted.headers["cache-control"] == "no-store"
    assert calls == ["called", "called"]


def test_session_ends_exactly_at_expiry(database: Database, owner_id: uuid.UUID) -> None:
    created = utcnow()
    with database.session() as db, db.begin():
        token = create_session(db, owner_id, created)
    with database.session() as db:
        last_moment = created + LIFETIME - timedelta(microseconds=1)
        assert find_session_id(db, token, last_moment) is not None
        assert find_session_id(db, token, created + LIFETIME) is None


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
def test_writes_need_the_exact_origin_even_when_signed_in(
    settings: Settings, database: Database, owner_id: uuid.UUID, origins: list[str]
) -> None:
    app, calls = probe_app(settings)
    client = client_for(app, new_session(database, owner_id))

    response = client.post(PROBE, headers=[("Origin", origin) for origin in origins])

    assert response.status_code == 403
    assert response.json()["code"] == "origin_not_allowed"
    assert calls == []


def test_without_app_origin_every_write_is_refused() -> None:
    app, calls = probe_app(make_settings(app_origin=None))
    assert client_for(app).post(PROBE, headers={"Origin": ORIGIN}).status_code == 403
    assert calls == []


@pytest.mark.parametrize("origin", [ORIGIN, "https://evil.example"])
def test_denied_requests_never_read_the_body(origin: str) -> None:
    app, calls = probe_app(make_settings())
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
        "headers": [(b"origin", origin.encode()), (b"content-length", b"1000000")],
    }
    asyncio.run(app(scope, receive, send))

    assert sent[0]["status"] in (401, 403)
    assert calls == []


@pytest.mark.parametrize("url", [None, "postgresql://nobody@127.0.0.1:1/none_test"])
def test_database_trouble_fails_closed(url: str | None) -> None:
    app, calls = probe_app(make_settings(database_url=url))
    response = client_for(app, "some-token").get(PROBE)
    assert response.status_code == 503
    assert response.json()["code"] == "auth_unavailable"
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


def test_errors_never_leak_details_or_echo_input(
    settings: Settings, database: Database, owner_id: uuid.UUID
) -> None:
    app = create_app(settings)

    @app.get("/api/v1/_boom")
    def boom() -> None:
        raise ValueError("canary-internal-detail")

    @app.get("/api/v1/_number")
    def number(n: int) -> int:
        return n

    client = TestClient(app, base_url=ORIGIN, raise_server_exceptions=False)
    client.cookies.set(COOKIE, new_session(database, owner_id))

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
        make_settings(app_env=env, app_origin=origin)
    assert "canary" not in str(error.value)


def test_origin_is_normalised_and_https_means_secure_cookies() -> None:
    settings = make_settings(app_origin="https://Example.COM/")
    assert settings.app_origin == "https://example.com"
    assert settings.secure_cookies
    assert not make_settings().secure_cookies


def test_create_owner_is_repeatable_and_never_replaces(database: Database) -> None:
    with database.session() as db, db.begin():
        assert create_owner(db) == "Owner created."
    with database.session() as db:
        first = db.scalars(select(Owner.id)).all()
    with database.session() as db, db.begin():
        assert "Nothing changed" in create_owner(db)
    with database.session() as db:
        assert db.scalars(select(Owner.id)).all() == first


def test_database_allows_one_owner_only(database: Database, owner_id: uuid.UUID) -> None:
    with database.session() as db, pytest.raises(IntegrityError):
        db.add(Owner())
        db.commit()


def test_database_rejects_a_negative_failure_count(database: Database, owner_id: uuid.UUID) -> None:
    with database.session() as db, pytest.raises(IntegrityError):
        db.execute(update(Owner).values(failed_count=-1))


def test_database_rejects_a_session_that_expires_before_it_starts(
    database: Database, owner_id: uuid.UUID
) -> None:
    now = utcnow()
    with database.session() as db, pytest.raises(IntegrityError):
        db.add(AuthSession(owner_id=owner_id, token_hash=b"x", created_at=now, expires_at=now))
        db.commit()
    assert session_count(database) == 0


def test_migrations_match_models_and_can_be_reversed(
    alembic_config: Config, database: Database
) -> None:
    command.check(alembic_config)  # fails if models and migrations differ
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)


def test_moving_to_code_sign_in_keeps_the_owner_and_sessions(
    alembic_config: Config, database: Database
) -> None:
    command.downgrade(alembic_config, "0003")
    try:
        with database.session() as db, db.begin():
            db.execute(text("INSERT INTO owner (google_sub) VALUES ('old-google-id')"))
            db.execute(
                text(
                    "INSERT INTO auth_session (owner_id, token_hash, created_at, expires_at) "
                    "SELECT id, 'h', now(), now() + interval '1 day' FROM owner"
                )
            )
    finally:
        command.upgrade(alembic_config, "head")

    with database.session() as db:
        owner = db.scalars(select(Owner)).one()
        assert (owner.failed_count, owner.last_totp_step) == (0, None)
    assert session_count(database) == 1


def test_going_back_to_google_sign_in_never_deletes_the_owner(
    alembic_config: Config, database: Database, owner_id: uuid.UUID
) -> None:
    with pytest.raises(IntegrityError):  # there is no Google account ID to restore
        command.downgrade(alembic_config, "0003")

    command.check(alembic_config)  # the failed downgrade changed nothing
    with database.session() as db:
        assert db.scalars(select(Owner.id)).all() == [owner_id]


def test_settings_with_a_changed_origin_keep_the_database(settings: Settings) -> None:
    assert with_settings(settings, app_origin=None).database_url == settings.database_url
