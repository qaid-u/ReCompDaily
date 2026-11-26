"""Sign-in routes.

Sign-in and the callback are browser page loads, so their failures go back to the app
with a code from a fixed list instead of returning JSON. The callback is the one GET
that changes data; it is protected by the OAuth state, PKCE and nonce.
"""

import logging

import httpx2
from authlib.integrations.starlette_client import OAuthError, StarletteOAuth2App
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from app.auth.google import verified_subject
from app.auth.models import Owner
from app.auth.sessions import (
    clear_session_cookie,
    create_session,
    revoke_session,
    set_session_cookie,
    utcnow,
)
from app.config import Settings
from app.db import Database
from app.errors import problem

logger = logging.getLogger(__name__)

LOGIN_PATH = "/api/v1/auth/login"
CALLBACK_PATH = "/api/v1/auth/callback"


class OwnerNotSetUp(Exception):
    pass


def _back_to_app(error_code: str) -> RedirectResponse:
    return RedirectResponse(f"/?auth_error={error_code}", status_code=303)


def _start_session_for(database: Database, subject: str) -> str | None:
    """A new session token if `subject` is the owner, otherwise None."""
    with database.session() as db, db.begin():
        owner = db.scalar(select(Owner))
        if owner is None:
            raise OwnerNotSetUp
        if owner.google_sub != subject:
            return None
        return create_session(db, owner.id, utcnow())


def register_auth_routes(
    app: FastAPI,
    settings: Settings,
    database: Database,
    google: StarletteOAuth2App | None,
) -> None:
    """`google` is None when sign-in settings are incomplete."""

    @app.get(LOGIN_PATH, response_model=None)
    async def login(request: Request) -> Response:
        if google is None:
            return _back_to_app("unavailable")
        # Built from settings, never from the request, so it cannot be redirected elsewhere.
        redirect_uri = f"{settings.app_origin}{CALLBACK_PATH}"
        try:
            response: Response = await google.authorize_redirect(request, redirect_uri)
        except (httpx2.HTTPError, ValueError, RuntimeError) as error:
            logger.warning("sign-in could not start: %s", type(error).__name__)
            return _back_to_app("unavailable")
        return response

    @app.get(CALLBACK_PATH, response_model=None)
    async def callback(request: Request) -> Response:
        if google is None:
            return _back_to_app("unavailable")
        try:
            subject = await verified_subject(google, request)
        except OAuthError as error:
            return _back_to_app("cancelled" if error.error == "access_denied" else "failed")
        except httpx2.HTTPError as error:
            logger.warning("Google request failed: %s", type(error).__name__)
            return _back_to_app("unavailable")
        except Exception as error:  # any other failure must also end without a session
            logger.warning("sign-in rejected: %s", type(error).__name__)
            return _back_to_app("failed")
        finally:
            request.session.clear()  # each sign-in attempt can be used once

        try:
            token = await run_in_threadpool(_start_session_for, database, subject)
        except OwnerNotSetUp:
            logger.warning("sign-in refused: the owner has not been created")
            return _back_to_app("unavailable")
        except (SQLAlchemyError, RuntimeError) as error:
            logger.error("sign-in could not be saved: %s", type(error).__name__)
            return _back_to_app("unavailable")
        if token is None:
            return _back_to_app("denied")

        response = RedirectResponse("/", status_code=303)
        set_session_cookie(response, settings, token)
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
