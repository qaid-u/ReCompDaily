from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    app_env: Literal["development", "test", "production"] = "production"
    app_tz: str = "Asia/Kuala_Lumpur"
    database_url: SecretStr | None = None
    ai_provider: str = "fake"
    ai_provider_key: SecretStr | None = None
    ai_model: str = ""
    # 0 disables AI, so a missing value fails closed.
    ai_daily_call_limit: int = Field(default=0, ge=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
