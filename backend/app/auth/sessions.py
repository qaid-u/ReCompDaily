"""Server-side sessions. The cookie holds a random token; the database holds only its hash."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session
from starlette.responses import Response

from app.auth.models import AuthSession
from app.config import Settings

LIFETIME = timedelta(days=30)
MAX_TOKEN_LENGTH = 128


def utcnow() -> datetime:
    return datetime.now(UTC)


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def create_session(db: Session, owner_id: uuid.UUID, now: datetime) -> str:
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            owner_id=owner_id, token_hash=_hash(token), created_at=now, expires_at=now + LIFETIME
        )
    )
    return token


def find_session_id(db: Session, token: str, now: datetime) -> uuid.UUID | None:
    """The session's ID if the token is known, unexpired and not revoked."""
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None
    return db.scalar(
        select(AuthSession.id).where(
            AuthSession.token_hash == _hash(token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )


def revoke_session(db: Session, session_id: uuid.UUID, now: datetime) -> None:
    db.execute(
        update(AuthSession)
        .where(AuthSession.id == session_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def revoke_all_sessions(db: Session, now: datetime) -> int:
    revoked = db.scalars(
        update(AuthSession)
        .where(AuthSession.revoked_at.is_(None))
        .values(revoked_at=now)
        .returning(AuthSession.id)
    )
    return len(revoked.all())


def cookie_name(settings: Settings) -> str:
    # Browsers accept the __Host- prefix only on Secure cookies for exactly this host.
    return "__Host-recomp_session" if settings.secure_cookies else "recomp_session"


def set_session_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        cookie_name(settings),
        token,
        max_age=int(LIFETIME.total_seconds()),
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        cookie_name(settings),
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="lax",
    )
