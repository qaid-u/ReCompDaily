"""Part B: sign-in with authenticator codes (AC-001, AC-002)."""

import hashlib
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.auth import cli
from app.auth.models import AuthSession, Owner
from app.auth.sessions import utcnow
from app.auth.signin import FAILURE_WINDOW, MAX_FAILURES
from app.auth.totp import code_for, decode_secret, new_secret, step_at
from app.config import Settings
from app.db import Database
from app.main import create_app
from tests.helpers import (
    ORIGIN,
    TOTP_KEY,
    TOTP_SECRET,
    make_settings,
    session_count,
    with_settings,
)

LOGIN = "/api/v1/auth/login"
SESSION = "/api/v1/auth/session"
LOGOUT = "/api/v1/auth/logout"


class Clock:
    """The time that sign-in sees. It starts in the middle of a 30-second step."""

    def __init__(self) -> None:
        self.now = datetime.fromtimestamp(step_at(utcnow()) * 30 + 15, utcnow().tzinfo)

    def code(self, offset: int = 0) -> str:
        return code_for(TOTP_KEY, step_at(self.now) + offset)

    def wrong_code(self) -> str:
        accepted = {self.code(offset) for offset in (-1, 0, 1)}
        return next(c for c in ("000000", "111111", "222222", "333333") if c not in accepted)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    clock = Clock()
    monkeypatch.setattr("app.auth.signin.utcnow", lambda: clock.now)
    return clock


def make_client(settings: Settings, origin: str = ORIGIN) -> TestClient:
    return TestClient(create_app(settings), base_url=origin)


def sign_in(client: TestClient, code: str, origin: str | None = ORIGIN) -> Response:
    headers = {} if origin is None else {"Origin": origin}
    return client.post(LOGIN, json={"code": code}, headers=headers)


def assert_refused(response: Response, status: int, code: str) -> None:
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["cache-control"] == "no-store"
    assert "set-cookie" not in response.headers


def failed_count(database: Database) -> int:
    with database.session() as db:
        return db.scalars(select(Owner.failed_count)).one()


def use_up_guesses(client: TestClient, clock: Clock, count: int = MAX_FAILURES) -> None:
    for _ in range(count):
        assert_refused(sign_in(client, clock.wrong_code()), 401, "invalid_code")


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (59, "94287082"),
        (1111111109, "07081804"),
        (1111111111, "14050471"),
        (1234567890, "89005924"),
        (2000000000, "69279037"),
        (20000000000, "65353130"),
    ],
)
def test_codes_match_the_published_examples(seconds: int, expected: str) -> None:
    """RFC 6238 appendix B (SHA-1). Six digits are the last six of the eight."""
    key = b"12345678901234567890"
    assert code_for(key, seconds // 30, digits=8) == expected
    assert code_for(key, seconds // 30) == expected[-6:]


def test_a_new_secret_is_long_enough_random_and_survives_typing() -> None:
    first, second = new_secret(), new_secret()
    key = decode_secret(first)

    assert first != second
    assert key is not None and len(key) == 20
    typed = " ".join(first[i : i + 4] for i in range(0, len(first), 4)).lower()
    assert decode_secret(typed) == key


def test_owner_signs_in_then_signs_out_for_good(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    client = make_client(settings)
    response = sign_in(client, clock.code())

    assert (response.status_code, response.content) == (204, b"")
    assert response.headers["cache-control"] == "no-store"
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith("recomp_session=")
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
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    first, second = make_client(settings), make_client(settings)
    assert sign_in(first, clock.code()).status_code == 204
    clock.now += timedelta(seconds=30)  # the second phone needs the next code
    assert sign_in(second, clock.code()).status_code == 204

    first.post(LOGOUT, headers={"Origin": ORIGIN})

    assert first.get(SESSION).status_code == 401
    assert second.get(SESSION).status_code == 200


def test_https_uses_a_secure_host_cookie(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    origin = "https://recomp.test"
    client = make_client(with_settings(settings, app_origin=origin), origin)

    response = sign_in(client, clock.code(), origin)

    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith("__host-recomp_session=")
    assert "secure" in cookie and "path=/;" in cookie and "domain=" not in cookie
    assert client.get(SESSION).status_code == 200
    out = client.post(LOGOUT, headers={"Origin": origin})
    assert "secure" in out.headers["set-cookie"].lower()


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_codes_next_to_the_current_one_are_accepted(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock, offset: int
) -> None:
    assert sign_in(make_client(settings), clock.code(offset)).status_code == 204
    assert session_count(database) == 1


@pytest.mark.parametrize("offset", [-20, -2, 2, 20])
def test_expired_and_future_codes_are_refused(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock, offset: int
) -> None:
    assert_refused(sign_in(make_client(settings), clock.code(offset)), 401, "invalid_code")
    assert (session_count(database), failed_count(database)) == (0, 1)


def test_a_wrong_code_creates_no_session(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    client = make_client(settings)
    assert_refused(sign_in(client, clock.wrong_code()), 401, "invalid_code")
    assert client.get(SESSION).status_code == 401
    assert (session_count(database), failed_count(database)) == (0, 1)


def test_no_code_works_twice_and_older_ones_stop_working(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    assert sign_in(make_client(settings), clock.code()).status_code == 204

    assert_refused(sign_in(make_client(settings), clock.code()), 401, "invalid_code")
    assert_refused(sign_in(make_client(settings), clock.code(-1)), 401, "invalid_code")

    assert session_count(database) == 1
    assert sign_in(make_client(settings), clock.code(1)).status_code == 204


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not json",
        b"[]",
        b"{}",
        b'{"code": ""}',
        b'{"code": "12345"}',
        b'{"code": "1234567"}',
        b'{"code": "12345a"}',
        b'{"code": " 123456"}',
        b'{"code": "123456\\n"}',
        b'{"code": 123456}',
        b'{"code": null}',
        '{"code": "١٢٣٤٥٦"}'.encode(),
        b'{"code": "123456", "extra": 1}',
        b"\xff\xfe",
    ],
)
def test_malformed_requests_are_refused_without_using_up_a_guess(
    settings: Settings, database: Database, owner_id: uuid.UUID, body: bytes
) -> None:
    response = make_client(settings).post(LOGIN, content=body, headers={"Origin": ORIGIN})

    assert_refused(response, 422, "validation_error")
    assert "123456" not in response.text  # the input is never echoed
    assert (session_count(database), failed_count(database)) == (0, 0)


def test_a_large_body_is_refused(
    settings: Settings, database: Database, owner_id: uuid.UUID
) -> None:
    body = b'{"code": "123456"}' + b" " * 10_000
    response = make_client(settings).post(LOGIN, content=body, headers={"Origin": ORIGIN})

    assert_refused(response, 413, "request_too_large")
    assert (session_count(database), failed_count(database)) == (0, 0)


@pytest.mark.parametrize("origin", [None, "null", "https://evil.example"])
def test_sign_in_needs_the_app_origin(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    clock: Clock,
    origin: str | None,
) -> None:
    client = make_client(settings)
    for code in (clock.wrong_code(), clock.code()):
        assert_refused(sign_in(client, code, origin), 403, "origin_not_allowed")
    assert (session_count(database), failed_count(database)) == (0, 0)


def test_one_guess_short_of_the_limit_still_signs_in(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    client = make_client(settings)
    use_up_guesses(client, clock, MAX_FAILURES - 1)
    assert sign_in(client, clock.code()).status_code == 204


def test_too_many_wrong_codes_block_new_sign_ins_but_not_open_sessions(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    clock: Clock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    signed_in = make_client(settings)
    assert sign_in(signed_in, clock.code()).status_code == 204
    clock.now += timedelta(seconds=90)
    stranger = make_client(settings)
    use_up_guesses(stranger, clock)
    assert "blocked" in caplog.text

    for code in (clock.code(), clock.wrong_code()):  # right and wrong look the same
        response = sign_in(stranger, code)
        assert_refused(response, 429, "too_many_attempts")
        assert response.headers["retry-after"] == "86400"

    assert (session_count(database), failed_count(database)) == (1, MAX_FAILURES)
    assert signed_in.get(SESSION).status_code == 200


def test_the_block_ends_after_exactly_one_window(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    client = make_client(settings)
    start = clock.now
    use_up_guesses(client, clock)

    clock.now = start + FAILURE_WINDOW - timedelta(seconds=1)
    blocked = sign_in(client, clock.code())
    assert_refused(blocked, 429, "too_many_attempts")
    assert blocked.headers["retry-after"] == "1"

    clock.now = start + FAILURE_WINDOW
    assert_refused(sign_in(client, clock.wrong_code()), 401, "invalid_code")
    assert failed_count(database) == 1  # a new window began
    assert sign_in(client, clock.code()).status_code == 204


def test_the_window_starts_at_the_first_wrong_code(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    client = make_client(settings)
    start = clock.now
    use_up_guesses(client, clock, 1)
    clock.now = start + FAILURE_WINDOW - timedelta(hours=1)
    use_up_guesses(client, clock, MAX_FAILURES - 1)

    blocked = sign_in(client, clock.code())

    assert_refused(blocked, 429, "too_many_attempts")
    assert blocked.headers["retry-after"] == "3600"


def test_signing_in_does_not_give_back_guesses(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    client = make_client(settings)
    use_up_guesses(client, clock, MAX_FAILURES - 1)
    assert sign_in(client, clock.code()).status_code == 204

    use_up_guesses(client, clock, 1)

    assert_refused(sign_in(client, clock.code(1)), 429, "too_many_attempts")


def test_the_unlock_command_allows_sign_in_again(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    clock: Clock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(settings)
    use_up_guesses(client, clock)
    monkeypatch.setattr(cli, "get_settings", lambda: settings)

    assert cli.main(["unlock"]) == 0

    assert failed_count(database) == 0
    assert sign_in(client, clock.code()).status_code == 204


def test_unlock_without_an_owner_says_so(
    settings: Settings,
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    assert cli.main(["unlock"]) == 1
    assert "create-owner" in capsys.readouterr().err


def test_the_new_secret_command_needs_no_settings(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail() -> None:
        raise AssertionError("settings were read")

    monkeypatch.setattr(cli, "get_settings", fail)

    assert cli.main(["new-secret"]) == 0

    assert decode_secret(capsys.readouterr().out.splitlines()[0]) is not None


def at_the_same_time(settings: Settings, codes: list[str]) -> list[int]:
    clients = [make_client(settings) for _ in codes]
    ready = Barrier(len(codes))

    def attempt(client: TestClient, code: str) -> int:
        ready.wait(timeout=30)
        return sign_in(client, code).status_code

    with ThreadPoolExecutor(max_workers=len(codes)) as pool:
        return sorted(pool.map(attempt, clients, codes))


def test_parallel_guesses_get_no_extra_tries(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    statuses = at_the_same_time(settings, [clock.wrong_code()] * 30)

    assert statuses == [401] * MAX_FAILURES + [429] * (30 - MAX_FAILURES)
    assert (session_count(database), failed_count(database)) == (0, MAX_FAILURES)


def test_one_code_sent_in_parallel_starts_one_session(
    settings: Settings, database: Database, owner_id: uuid.UUID, clock: Clock
) -> None:
    statuses = at_the_same_time(settings, [clock.code()] * 8)

    assert statuses == [204] + [401] * 7
    assert session_count(database) == 1


def test_sign_in_is_refused_until_the_owner_exists(
    settings: Settings, database: Database, clock: Clock
) -> None:
    assert_refused(sign_in(make_client(settings), clock.code()), 503, "sign_in_unavailable")
    assert session_count(database) == 0


@pytest.mark.parametrize("url", [None, "postgresql://nobody@127.0.0.1:1/none_test"])
def test_database_failure_during_sign_in_creates_no_session(url: str | None) -> None:
    client = make_client(make_settings(database_url=url))
    assert_refused(sign_in(client, "123456"), 503, "sign_in_unavailable")


@pytest.mark.parametrize(
    "secret",
    [
        None,
        "",
        "dummy-totp-secret-replace-me",  # the value in .env.example
        "JBSWY3DPEHPK3PXP",  # valid base32, but only 10 bytes
        "not base32 !!!",
        "é" * 40,
    ],
)
def test_without_a_usable_secret_sign_in_is_off(
    settings: Settings, database: Database, owner_id: uuid.UUID, secret: str | None
) -> None:
    client = make_client(with_settings(settings, totp_secret=secret))
    assert_refused(sign_in(client, "123456"), 503, "sign_in_unavailable")
    assert (session_count(database), failed_count(database)) == (0, 0)


@pytest.mark.parametrize("method", ["GET", "PUT"])
def test_only_a_post_is_public(method: str) -> None:
    client = make_client(make_settings())
    response = client.request(method, LOGIN, headers={"Origin": ORIGIN})
    assert response.status_code == 401


def test_the_google_callback_is_gone() -> None:
    assert make_client(make_settings()).get("/api/v1/auth/callback").status_code == 401


def test_secrets_and_codes_stay_out_of_responses_and_logs(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    clock: Clock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="app")
    client = make_client(settings)
    wrong, right = clock.wrong_code(), clock.code()
    refused = sign_in(client, wrong)
    accepted = sign_in(client, right)
    token = client.cookies["recomp_session"]

    seen = refused.text + str(refused.headers) + accepted.text + caplog.text

    assert TOTP_SECRET not in seen and "canary" not in seen
    assert wrong not in refused.text and wrong not in caplog.text
    assert right not in caplog.text and token not in caplog.text
    assert TOTP_SECRET not in repr(settings)


def test_failed_sign_out_says_so_and_keeps_the_cookie(
    settings: Settings,
    database: Database,
    owner_id: uuid.UUID,
    clock: Clock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(settings)
    sign_in(client, clock.code())

    def broken(*args: Any) -> None:
        raise SQLAlchemyError("boom")

    monkeypatch.setattr("app.auth.routes.revoke_session", broken)
    response = client.post(LOGOUT, headers={"Origin": ORIGIN})

    assert response.status_code == 503
    assert "set-cookie" not in response.headers
    assert client.get(SESSION).status_code == 200
