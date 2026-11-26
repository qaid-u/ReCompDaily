"""One sign-in attempt: check a code, limit wrong guesses and start a session.

A 6-digit code is short, so the limit on wrong guesses is what protects the app. The
owner row is locked for the whole attempt: parallel requests are handled one at a time,
so they can neither get extra guesses nor use one code twice.
"""

import logging
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Owner
from app.auth.sessions import create_session, utcnow
from app.auth.totp import matching_step

logger = logging.getLogger(__name__)

MAX_FAILURES = 10
FAILURE_WINDOW = timedelta(hours=24)


class OwnerNotSetUp(Exception):
    pass


@dataclass(frozen=True)
class SignedIn:
    token: str


@dataclass(frozen=True)
class WrongCode:
    pass


@dataclass(frozen=True)
class Blocked:
    retry_after: timedelta


def attempt_sign_in(db: Session, key: bytes, code: str) -> SignedIn | WrongCode | Blocked:
    """Call inside a transaction, and commit it even when the code is refused."""
    owner = db.scalar(select(Owner).with_for_update())
    if owner is None:
        raise OwnerNotSetUp
    now = utcnow()  # read after the lock, which another attempt may have held

    started = owner.failed_window_started_at
    window_open = started is not None and now - started < FAILURE_WINDOW
    if started is not None and window_open and owner.failed_count >= MAX_FAILURES:
        return Blocked(started + FAILURE_WINDOW - now)  # the code is not even checked

    step = matching_step(key, code, now, owner.last_totp_step)
    if step is not None:
        # A success does not reset the count, so the limit holds for every window.
        owner.last_totp_step = step
        return SignedIn(create_session(db, owner.id, now))

    if not window_open:
        owner.failed_window_started_at = now
        owner.failed_count = 0
    owner.failed_count += 1
    if owner.failed_count == MAX_FAILURES:
        logger.warning("new sign-ins are blocked after too many wrong codes")
    return WrongCode()


def unlock(db: Session) -> None:
    owner = db.scalar(select(Owner).with_for_update())
    if owner is None:
        raise OwnerNotSetUp
    owner.failed_count = 0
    owner.failed_window_started_at = None
