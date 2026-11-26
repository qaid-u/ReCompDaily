"""Sign-in routes. Sign-in takes a 6-digit code from Google Authenticator."""

import logging
import math

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import Response

from app.auth.sessions import (
    clear_session_cookie,
    revoke_session,
    set_session_cookie,
    utcnow,
)
from app.auth.signin import Blocked, OwnerNotSetUp, SignedIn, WrongCode, attempt_sign_in
from app.config import Settings
from app.db import Database
from app.errors import problem

logger = logging.getLogger(__name__)

LOGIN_PATH = "/api/v1/auth/login"
# The only public route that reads a body, so it reads very little.
MAX_BODY_BYTES = 256


class LoginBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(pattern=r"^[0-9]{6}$")


async def _read_small_body(request: Request) -> bytes | None:
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            return None
    return body


def _unavailable() -> Response:
    return problem(503, "sign_in_unavailable", "Sign-in is unavailable")


def register_auth_routes(app: FastAPI, settings: Settings, database: Database) -> None:
    key = settings.totp_key  # None when sign-in settings are incomplete

    def attempt(code: str, totp_key: bytes) -> SignedIn | WrongCode | Blocked:
        with database.session() as db, db.begin():
            return attempt_sign_in(db, totp_key, code)

    @app.post(LOGIN_PATH, response_model=None)
    async def login(request: Request) -> Response:
        if key is None:
            return _unavailable()
        raw = await _read_small_body(request)
        if raw is None:
            return problem(413, "request_too_large", "Request is too large")
        try:
            body = LoginBody.model_validate_json(raw)
        except ValidationError:
            # A malformed code cannot be right, so it does not use up a guess.
            field = {"field": "body.code", "message": "Enter the 6-digit code"}
            return problem(422, "validation_error", "Check the highlighted fields", errors=[field])

        try:
            result = await run_in_threadpool(attempt, body.code, key)
        except OwnerNotSetUp:
            logger.warning("sign-in refused: the owner has not been created")
            return _unavailable()
        except (SQLAlchemyError, RuntimeError) as error:
            logger.error("sign-in could not be checked: %s", type(error).__name__)
            return _unavailable()

        if isinstance(result, Blocked):
            wait = str(math.ceil(result.retry_after.total_seconds()))
            return problem(
                429, "too_many_attempts", "Too many wrong codes", headers={"Retry-After": wait}
            )
        if isinstance(result, WrongCode):
            return problem(401, "invalid_code", "That code was not accepted")
        response = Response(status_code=204)
        set_session_cookie(response, settings, result.token)
        return response

    @app.get("/api/v1/auth/session")
    def current_session() -> dict[str, bool]:
        return {"signed_in": True}  # the access gate has already checked the session

    @app.post("/api/v1/auth/logout", response_model=None)
    def logout(request: Request) -> Response:
        try:
            with database.session() as db, db.begin():
                revoke_session(db, request.state.session_id, utcnow())
        except SQLAlchemyError as error:
            # Keep the cookie: the session is still live, so the owner must be able to retry.
            logger.error("sign-out failed: %s", type(error).__name__)
            return problem(503, "auth_unavailable", "Sign-out failed. Try again")
        response = Response(status_code=204)
        clear_session_cookie(response, settings)
        return response
