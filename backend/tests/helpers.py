"""Test values only."""

from typing import Any

from app.config import Settings

ORIGIN = "http://localhost:5173"


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {"app_env": "test", "app_origin": ORIGIN, "database_url": None}
    return Settings(_env_file=None, **(values | overrides))
