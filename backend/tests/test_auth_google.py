"""Part B: Google sign-in against a fake Google (AC-001, AC-002)."""

import hashlib
import logging
import time
import uuid
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.auth.cli import HELPER_ORIGIN, build_id_helper
from app.auth.models import AuthSession
from app.config import Settings
from app.db import Database
from app.main import create_app
from tests.fake_google import OTHER_KEY, FakeGoogle
from tests.helpers import (
    CLIENT_ID,
    CLIENT_SECRET,
    ORIGIN,
    OWNER_SUB,
    make_settings,
    session_count,
    with_settings,
)

LOGIN = "/api/v1/auth/login"
CALLBACK = "/api/v1/auth/callback"
SESSION = "/api/v1/auth/session"
LOGOUT = "/api/v1/auth/logout"


@pytest.fixture
def google() -> FakeGoogle:
    return FakeGoogle(CLIENT_ID, CLIENT_SECRET)


def make_client(settings: Settings, google: FakeGoogle, origin: str = ORIGIN) -> TestClient:
    app = create_app(settings, google.transport())
    return TestClient(app, base_url=origin, follow_redirects=False)


def start(client: TestClient) -> str:
    response = client.get(LOGIN)
    assert response.status_code == 302
    return response.headers["location"]


def sign_in(client: TestClient, google: FakeGoogle, subject: str = OWNER_SUB) -> httpx2.Response:
    return client.get(f"{CALLBACK}?{google.approve(start(client), subject)}")


def assert_refused(response: httpx2.Response, code: str, database: Database) -> None:
    assert response.status_code == 303
    assert response.headers["location"] == f"/?auth_error={code}"
    assert "recomp_session=" not in response.headers.get("set-cookie", "")
    assert session_count(database) == 0


def test_login_asks_only_for_the_account_id_and_a_fixed_callback(
    settings: Settings, google: FakeGoogle
) -> None:
    client = make_client(settings, google)
    response = client.get(
        f"{LOGIN}?redirect_uri=https://evil.example", headers={"Host": "evil.example"}
    )
    url = urlsplit(response.headers["location"])
    asked = dict(parse_qsl(url.query))

    assert url.netloc == "accounts.google.com"
    assert asked["scope"] == "openid"
    assert asked["redirect_uri"] == f"{ORIGIN}{CALLBACK}"
    assert asked["code_challenge_method"] == "S256"
    assert asked["state"] and asked["nonce"] and asked["code_challenge"]
    temporary = response.headers["set-cookie"].lower()
    assert "recomp_oauth=" in temporary and "max-age=600" in temporary
    assert "httponly" in temporary and "samesite=lax" in temporary


def test_owner_signs_in_then_signs_out_for_good(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    client = make_client(settings, google)
    response = sign_in(client, google)

    assert (response.status_code, response.headers["location"]) == (303, "/")
    cookie = next(
        c for c in response.headers.get_list("set-cookie") if c.startswith("recomp_session=")
    ).lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert "path=/;" in cookie and "max-age=2592000" in cookie
    token = client.cookies["recomp_session"]
    with database.session() as db:
        assert db.scalars(select(AuthSession.token_hash)).all() == [
            hashlib.sha256(token.encode()).digest()
        ]
    assert client.get(SESSION).json() == {"signed_in": True}

    out = client.post(LOGOUT, headers={"Origin": ORIGIN})
    assert out.status_code == 204
    assert 'recomp_session=""' in out.headers["set-cookie"]
    client.cookies.set("recomp_session", token)  # an old copy of the cookie
    assert client.get(SESSION).status_code == 401
    assert client.post(LOGOUT, headers={"Origin": ORIGIN}).status_code == 401


def test_signing_out_one_phone_keeps_the_other(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    first, second = make_client(settings, google), make_client(settings, google)
    sign_in(first, google)
    sign_in(second, google)

    first.post(LOGOUT, headers={"Origin": ORIGIN})

    assert first.get(SESSION).status_code == 401
    assert second.get(SESSION).status_code == 200


def test_https_uses_a_secure_host_cookie(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    origin = "https://recomp.test"
    client = make_client(with_settings(settings, app_origin=origin), google, origin)

    response = sign_in(client, google)

    cookie = next(
        c for c in response.headers.get_list("set-cookie") if c.startswith("__Host-recomp_session=")
    ).lower()
    assert "secure" in cookie and "path=/;" in cookie and "domain=" not in cookie
    assert client.get(SESSION).status_code == 200
    out = client.post(LOGOUT, headers={"Origin": origin})
    assert "secure" in out.headers["set-cookie"].lower()


def test_another_google_account_gets_no_session(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    client = make_client(settings, google)
    assert_refused(sign_in(client, google, "someone-else"), "denied", database)
    assert client.get(SESSION).status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"nonce": "wrong"},
        {"nonce": None},
        {"aud": "another-app"},
        {"aud": "another-app", "azp": CLIENT_ID},
        {"aud": [CLIENT_ID, "another-app"], "azp": CLIENT_ID},
        {"azp": "another-app"},
        {"iss": "https://evil.example"},
        {"exp": int(time.time()) - 3600},
        {"exp": None},
        {"sub": None},
        {"sub": ""},
    ],
)
def test_bad_id_token_claims_are_rejected(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    google: FakeGoogle,
    claims: dict[str, Any],
) -> None:
    google.claims = claims
    assert_refused(sign_in(make_client(settings, google), google), "failed", database)


def test_wrongly_signed_token_is_rejected(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    google.signing_key = OTHER_KEY
    assert_refused(sign_in(make_client(settings, google), google), "failed", database)


def test_unvalidated_user_info_is_ignored_when_the_id_token_is_missing(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    google.omit_id_token = True
    google.token_extra = {"userinfo": {"sub": OWNER_SUB, "aud": CLIENT_ID}}
    assert_refused(sign_in(make_client(settings, google), google), "failed", database)


@pytest.mark.parametrize("change", ["wrong_state", "no_cookie", "forged_cookie", "no_parameters"])
def test_bad_state_is_rejected(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    google: FakeGoogle,
    change: str,
) -> None:
    client = make_client(settings, google)
    query = google.approve(start(client), OWNER_SUB)
    if change == "wrong_state":
        query = query.split("&state=")[0] + "&state=wrong"
    if change in ("no_cookie", "forged_cookie"):
        client.cookies.clear()
    if change == "forged_cookie":
        client.cookies.set("recomp_oauth", "forged.value.here")
    if change == "no_parameters":
        query = ""

    assert_refused(client.get(f"{CALLBACK}?{query}"), "failed", database)


def test_cancelling_at_google_creates_no_session(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    client = make_client(settings, google)
    start(client)
    response = client.get(f"{CALLBACK}?error=access_denied&state=anything")
    assert_refused(response, "cancelled", database)


def test_a_callback_works_only_once(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    client = make_client(settings, google)
    query = google.approve(start(client), OWNER_SUB)
    temporary = client.cookies["recomp_oauth"]
    assert client.get(f"{CALLBACK}?{query}").headers["location"] == "/"

    again = client.get(f"{CALLBACK}?{query}")
    # Even with the old temporary cookie put back, the one-time code is spent.
    client.cookies.set("recomp_oauth", temporary, path="/api/v1/auth")
    replayed = client.get(f"{CALLBACK}?{query}")

    assert again.headers["location"] == "/?auth_error=failed"
    assert replayed.headers["location"] == "/?auth_error=failed"
    assert session_count(database) == 1


def test_sign_in_is_refused_until_the_owner_exists(
    settings: Settings, database: Database, google: FakeGoogle
) -> None:
    assert_refused(sign_in(make_client(settings, google), google), "unavailable", database)


def test_google_being_down_creates_no_session(
    settings: Settings, database: Database, owner_id: uuid.UUID, google: FakeGoogle
) -> None:
    google.down = True
    response = make_client(settings, google).get(LOGIN)
    assert_refused(response, "unavailable", database)

    google.down = False
    client = make_client(settings, google)
    query = google.approve(start(client), OWNER_SUB)
    google.down = True
    assert_refused(client.get(f"{CALLBACK}?{query}"), "unavailable", database)


@pytest.mark.parametrize(("status", "code"), [(400, "failed"), (500, "unavailable")])
def test_token_errors_reveal_no_secrets(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    google: FakeGoogle,
    caplog: pytest.LogCaptureFixture,
    status: int,
    code: str,
) -> None:
    caplog.set_level(logging.DEBUG)
    google.token_status = status  # the fake error text contains the client secret

    response = sign_in(make_client(settings, google), google)

    assert_refused(response, code, database)
    assert "canary" not in response.text + str(response.headers) + caplog.text


def test_database_failure_during_sign_in_creates_no_session(google: FakeGoogle) -> None:
    settings = make_settings(database_url="postgresql://nobody@127.0.0.1:1/none_test")
    response = sign_in(make_client(settings, google), google)
    assert response.headers["location"] == "/?auth_error=unavailable"
    assert "recomp_session=" not in response.headers.get("set-cookie", "")


def test_failed_sign_out_says_so_and_keeps_the_cookie(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    google: FakeGoogle,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(settings, google)
    sign_in(client, google)

    def broken(*args: object) -> None:
        raise SQLAlchemyError("boom")

    monkeypatch.setattr("app.auth.routes.revoke_session", broken)
    response = client.post(LOGOUT, headers={"Origin": ORIGIN})

    assert response.status_code == 503
    assert "set-cookie" not in response.headers
    assert client.get(SESSION).status_code == 200


@pytest.mark.parametrize(
    "missing",
    [
        {"app_origin": None},
        {"google_client_id": None},
        {"google_client_secret": None},
        {"google_client_secret": ""},
        {"session_secret": None},
        {"session_secret": "dummy-session-secret-replace-me"},
    ],
)
def test_incomplete_settings_turn_sign_in_off(google: FakeGoogle, missing: dict[str, Any]) -> None:
    client = make_client(make_settings(**missing), google)
    for path in (LOGIN, f"{CALLBACK}?code=a&state=b"):
        response = client.get(path)
        assert response.headers["location"] == "/?auth_error=unavailable"
    assert google.calls == 0


def test_id_helper_shows_the_id_and_grants_nothing(google: FakeGoogle) -> None:
    shown: list[str] = []
    helper = build_id_helper(make_settings(), shown.append, google.transport())
    client = TestClient(helper, base_url=HELPER_ORIGIN, follow_redirects=False)
    asked = client.get("/").headers["location"]

    done = client.get(f"/callback?{google.approve(asked, 'my-account-id')}")

    assert shown == ["my-account-id"]
    assert "my-account-id" not in done.text
    assert "recomp_session" not in str(done.headers)


def test_id_helper_shows_nothing_for_a_bad_token(google: FakeGoogle) -> None:
    google.claims = {"aud": "another-app"}
    shown: list[str] = []
    helper = build_id_helper(make_settings(), shown.append, google.transport())
    client = TestClient(helper, base_url=HELPER_ORIGIN, follow_redirects=False)
    asked = client.get("/").headers["location"]

    response = client.get(f"/callback?{google.approve(asked, 'my-account-id')}")

    assert response.status_code == 400
    assert shown == []
