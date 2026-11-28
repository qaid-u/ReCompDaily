"""Migrations match the models and never delete the unused sign-in rows."""

import pytest
from alembic.config import Config
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.db import Database
from app.legacy_tables import AuthSession, Owner


def test_migrations_match_models_and_can_be_reversed(
    alembic_config: Config, database: Database
) -> None:
    command.check(alembic_config)  # fails if models and migrations differ
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)


def test_upgrading_from_0003_keeps_the_owner_and_sessions(
    alembic_config: Config, database: Database
) -> None:
    command.downgrade(alembic_config, "0003")
    try:
        with database.session() as db, db.begin():
            db.execute(text("INSERT INTO owner (google_sub) VALUES ('old-google-id')"))
            db.execute(
                text(
                    "INSERT INTO auth_session (owner_id, token_hash, created_at, expires_at) "
                    "SELECT id, 'h', now(), now() + interval '1 day' FROM owner"
                )
            )
    finally:
        command.upgrade(alembic_config, "head")

    with database.session() as db:
        owner = db.scalars(select(Owner)).one()
        assert (owner.failed_count, owner.last_totp_step) == (0, None)
        assert db.scalar(select(func.count()).select_from(AuthSession)) == 1


def test_downgrading_0004_never_deletes_the_owner(
    alembic_config: Config, database: Database
) -> None:
    with database.session() as db, db.begin():
        db.add(Owner())

    with pytest.raises(IntegrityError):  # there is no Google account ID to restore
        command.downgrade(alembic_config, "0003")

    command.check(alembic_config)  # the failed downgrade changed nothing
    with database.session() as db:
        assert db.scalar(select(func.count()).select_from(Owner)) == 1
