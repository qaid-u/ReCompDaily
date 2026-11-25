"""Test values only. None of these work anywhere outside the tests."""

from typing import Any

from sqlalchemy import func, select

from app.auth.models import AuthSession
from app.config import Settings
from app.db import Database

ORIGIN = "http://localhost:5173"
OWNER_SUB = "test-owner-sub"
CLIENT_ID = "test-client-id"
CLIENT_SECRET = "canary-client-secret"
SESSION_SECRET = "canary-session-secret-" + "x" * 32


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "app_env": "test",
        "app_origin": ORIGIN,
        "database_url": None,
        "google_client_id": CLIENT_ID,
        "google_client_secret": CLIENT_SECRET,
        "session_secret": SESSION_SECRET,
    }
    return Settings(_env_file=None, **(values | overrides))


def with_settings(settings: Settings, **overrides: Any) -> Settings:
    assert settings.database_url
    url = settings.database_url.get_secret_value()
    return make_settings(**({"database_url": url} | overrides))


def session_count(database: Database) -> int:
    with database.session() as db:
        return db.scalar(select(func.count()).select_from(AuthSession)) or 0
