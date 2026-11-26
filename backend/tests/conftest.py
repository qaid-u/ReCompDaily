import os
import uuid
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url

from alembic import command
from app.auth.models import Owner
from app.config import Settings
from app.db import Database
from tests.helpers import OWNER_SUB, make_settings

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    """Migrations against a disposable database. Never reads DATABASE_URL."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Set TEST_DATABASE_URL to a disposable Postgres database ending in _test")
    if not (make_url(url).database or "").endswith("_test"):
        pytest.fail("Refusing to use a TEST_DATABASE_URL whose database does not end in _test")
    config = Config(str(ALEMBIC_INI))
    config.attributes["settings"] = make_settings(database_url=url)
    command.upgrade(config, "head")
    return config


@pytest.fixture
def settings(alembic_config: Config) -> Settings:
    settings: Settings = alembic_config.attributes["settings"]
    return settings


@pytest.fixture
def database(settings: Settings) -> Database:
    database = Database(settings)
    with database.session() as db, db.begin():
        db.execute(text("TRUNCATE auth_session, owner"))
    return database


@pytest.fixture
def owner_id(database: Database) -> uuid.UUID:
    with database.session() as db, db.begin():
        owner = Owner(google_sub=OWNER_SUB)
        db.add(owner)
        db.flush()
        return owner.id
