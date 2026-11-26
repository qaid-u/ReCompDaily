"""Deny by default. Runs before routing and never reads a request body."""

import logging
import uuid

from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.auth.sessions import cookie_name, find_session_id, utcnow
from app.config import Settings
from app.db import Database
from app.errors import problem

logger = logging.getLogger(__name__)

# Adding to this list makes a route public. Everything else needs a session.
PUBLIC_ROUTES = frozenset(
    {
        ("GET", "/api/v1/health"),
        ("POST", "/api/v1/auth/login"),  # still needs the app's Origin, like every write
    }
)
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class AccessGate:
    def __init__(self, app: ASGIApp, settings: Settings, database: Database) -> None:
        self.app = app
        self.settings = settings
        self.database = database

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] != "http":
            await send({"type": "websocket.close", "code": 1008})
            return

        async def send_no_store(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Cache-Control"] = "no-store"
            await send(message)

        request = Request(scope)  # built without `receive`, so the body cannot be read
        method, path = scope["method"], scope["path"]

        if method not in SAFE_METHODS:
            origins = request.headers.getlist("origin")
            if self.settings.app_origin is None or origins != [self.settings.app_origin]:
                denied = problem(403, "origin_not_allowed", "Request origin is not allowed")
                await denied(scope, receive, send_no_store)
                return

        if (method, path) not in PUBLIC_ROUTES:
            token = request.cookies.get(cookie_name(self.settings), "")
            try:
                session_id = await run_in_threadpool(self._lookup, token) if token else None
            except (SQLAlchemyError, RuntimeError) as error:
                logger.error("session lookup failed: %s", type(error).__name__)
                unavailable = problem(503, "auth_unavailable", "Sign-in check is unavailable")
                await unavailable(scope, receive, send_no_store)
                return
            if session_id is None:
                signed_out = problem(401, "not_signed_in", "Sign in to continue")
                await signed_out(scope, receive, send_no_store)
                return
            scope.setdefault("state", {})["session_id"] = session_id

        await self.app(scope, receive, send_no_store)

    def _lookup(self, token: str) -> uuid.UUID | None:
        with self.database.session() as db:
            return find_session_id(db, token, utcnow())
