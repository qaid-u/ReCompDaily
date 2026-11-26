"""Operator commands, run on your own computer.

python -m app.auth.cli create-owner    allow the account in OWNER_GOOGLE_SUB
python -m app.auth.cli revoke-all      sign out every session
python -m app.auth.cli show-google-id  display your Google account ID
"""

import argparse
import re
import secrets
import sys
from collections.abc import Callable

import httpx2
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.routing import Route

from app.auth.google import build_google_client, verified_subject
from app.auth.models import Owner
from app.auth.sessions import revoke_all_sessions, utcnow
from app.config import Settings, get_settings
from app.db import Database

HELPER_PORT = 8765
HELPER_ORIGIN = f"http://127.0.0.1:{HELPER_PORT}"


def create_owner(db: Session, google_sub: str | None) -> str:
    """Create the single owner. Never replaces a different one."""
    if not google_sub or not re.fullmatch(r"[0-9A-Za-z_-]{1,255}", google_sub):
        raise ValueError("OWNER_GOOGLE_SUB is missing or has unexpected characters")
    if set(google_sub) == {"0"}:
        raise ValueError("OWNER_GOOGLE_SUB is still the example value")
    owner = db.scalar(select(Owner))
    if owner is None:
        db.add(Owner(google_sub=google_sub))
        return "Owner created."
    if owner.google_sub == google_sub:
        return "Owner already set. Nothing changed."
    raise ValueError("A different owner already exists. Nothing changed.")


def build_id_helper(
    settings: Settings,
    show: Callable[[str], None],
    transport: httpx2.AsyncBaseTransport | None = None,
) -> Starlette:
    """A throwaway sign-in page that reports the account ID. No database, no session."""
    google = build_google_client(settings, transport)

    async def start(request: Request) -> Response:
        response: Response = await google.authorize_redirect(request, f"{HELPER_ORIGIN}/callback")
        return response

    async def callback(request: Request) -> Response:
        try:
            subject = await verified_subject(google, request)
        except Exception:  # report failure without printing token or request details
            return PlainTextResponse("Sign-in failed. Start again at the first link.", 400)
        finally:
            request.session.clear()
        show(subject)
        return PlainTextResponse("Done. Your ID is in the terminal. No access was granted.")

    return Starlette(
        routes=[Route("/", start), Route("/callback", callback)],
        middleware=[
            Middleware(
                SessionMiddleware,
                secret_key=secrets.token_urlsafe(48),
                session_cookie="recomp_id_helper",
                max_age=600,
            )
        ],
    )


def _show_google_id(settings: Settings) -> None:
    if settings.app_env == "production":
        raise ValueError("show-google-id is for your own computer (APP_ENV=development)")
    import uvicorn  # development dependency, only needed here

    def show(subject: str) -> None:
        print(f"\nYour Google account ID:\n{subject}\nPut it in .env as OWNER_GOOGLE_SUB.")
        server.should_exit = True

    server = uvicorn.Server(
        uvicorn.Config(
            build_id_helper(settings, show),
            host="127.0.0.1",
            port=HELPER_PORT,
            log_level="critical",
            access_log=False,  # the callback address contains a one-time code
        )
    )
    print(
        f"Add {HELPER_ORIGIN}/callback to your Google client's redirect URIs.\n"
        f"Then open {HELPER_ORIGIN}/ and sign in. Press Ctrl+C to cancel."
    )
    server.run()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.auth.cli")
    parser.add_argument("command", choices=["create-owner", "revoke-all", "show-google-id"])
    command = parser.parse_args(argv).command
    settings = get_settings()
    try:
        if command == "show-google-id":
            _show_google_id(settings)
            return 0
        with Database(settings).session() as db, db.begin():
            if command == "create-owner":
                message = create_owner(db, settings.owner_google_sub)
            else:
                message = f"Sessions revoked: {revoke_all_sessions(db, utcnow())}"
        print(message)  # printed only after the transaction has committed
    except (ValueError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
