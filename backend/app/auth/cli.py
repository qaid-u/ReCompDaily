"""Operator commands, run on your own computer.

python -m app.auth.cli new-secret    make a key for TOTP_SECRET and Google Authenticator
python -m app.auth.cli create-owner  create the single owner
python -m app.auth.cli unlock        allow sign-in again after too many wrong codes
python -m app.auth.cli revoke-all    sign out every session
"""

import argparse
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Owner
from app.auth.sessions import revoke_all_sessions, utcnow
from app.auth.signin import OwnerNotSetUp, unlock
from app.auth.totp import new_secret
from app.config import get_settings
from app.db import Database

NEW_KEY_HELP = """
Keep this key private. Anyone who has it can make your sign-in codes.
1. Put it in the app's private settings (.env, or the host's settings) as TOTP_SECRET.
2. In Google Authenticator choose "Enter a setup key", type it, and pick "Time based".
If you are replacing an old key, also run revoke-all to sign out every device."""


def create_owner(db: Session) -> str:
    """Create the single owner. Never replaces an existing one."""
    if db.scalar(select(Owner.id)) is not None:
        return "Owner already exists. Nothing changed."
    db.add(Owner())
    return "Owner created."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.auth.cli")
    parser.add_argument("command", choices=["new-secret", "create-owner", "unlock", "revoke-all"])
    command = parser.parse_args(argv).command
    if command == "new-secret":  # needs no settings or database, and saves nothing
        print(f"{new_secret()}\n{NEW_KEY_HELP}")
        return 0
    try:
        with Database(get_settings()).session() as db, db.begin():
            if command == "create-owner":
                message = create_owner(db)
            elif command == "unlock":
                unlock(db)
                message = "Sign-in unlocked."
            else:
                message = f"Sessions revoked: {revoke_all_sessions(db, utcnow())}"
        print(message)  # printed only after the transaction has committed
    except OwnerNotSetUp:
        print("There is no owner yet. Run create-owner first.", file=sys.stderr)
        return 1
    except (ValueError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
