"""Test values only. None of these work anywhere outside the tests."""

import base64
from typing import Any

from sqlalchemy import func, select

from app.auth.models import AuthSession
from app.config import Settings
from app.db import Database

ORIGIN = "http://localhost:5173"
TOTP_KEY = b"canary-totp-key-0000"
TOTP_SECRET = base64.b32encode(TOTP_KEY).decode()


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "app_env": "test",
        "app_origin": ORIGIN,
        "database_url": None,
        "totp_secret": TOTP_SECRET,
    }
    return Settings(_env_file=None, **(values | overrides))


def with_settings(settings: Settings, **overrides: Any) -> Settings:
    assert settings.database_url
    url = settings.database_url.get_secret_value()
    return make_settings(**({"database_url": url} | overrides))


def session_count(database: Database) -> int:
    with database.session() as db:
        return db.scalar(select(func.count()).select_from(AuthSession)) or 0
