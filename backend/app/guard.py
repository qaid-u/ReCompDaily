"""Request protections that stay while the app has no sign-in. This is not access control.

Anyone who can reach the app can use it. These rules only stop another website, open in
the owner's browser, from writing to it, and stop API responses being cached. They run
before routing and never read a request body.
"""

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import Settings
from app.errors import problem

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class RequestGuard:
    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] != "http":
            await send({"type": "websocket.close", "code": 1008})
            return

        async def send_no_store(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"  # no guessing a reply is a page
            await send(message)

        if scope["method"] not in SAFE_METHODS:
            origins = Headers(scope=scope).getlist("origin")
            if self.settings.app_origin is None or origins != [self.settings.app_origin]:
                denied = problem(403, "origin_not_allowed", "Request origin is not allowed")
                await denied(scope, receive, send_no_store)
                return

        await self.app(scope, receive, send_no_store)
