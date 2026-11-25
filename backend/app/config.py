from functools import lru_cache
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
MIN_SESSION_SECRET_LENGTH = 32


class Settings(BaseSettings):
    # hide_input_in_errors keeps secrets out of startup error messages.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True)

    app_env: Literal["development", "test", "production"] = "production"
    app_tz: str = "Asia/Kuala_Lumpur"
    database_url: SecretStr | None = None
    ai_provider: str = "fake"
    ai_provider_key: SecretStr | None = None
    ai_model: str = ""
    # 0 disables AI, so a missing value fails closed.
    ai_daily_call_limit: int = Field(default=0, ge=0)
    # The address the browser uses, e.g. https://example.com. Writes must come from it.
    app_origin: str | None = None
    owner_google_sub: str | None = None
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    session_secret: SecretStr | None = None

    @field_validator("app_origin")
    @classmethod
    def _normalise_origin(cls, value: str | None) -> str | None:
        if not value:
            return None
        parts = urlsplit(value)
        if (
            parts.scheme not in ("http", "https")
            or not parts.hostname
            or "@" in parts.netloc
            or parts.path not in ("", "/")
            or parts.query
            or parts.fragment
        ):
            raise ValueError("APP_ORIGIN must be only scheme://host[:port]")
        return f"{parts.scheme}://{parts.netloc.lower()}"

    @model_validator(mode="after")
    def _require_https(self) -> Self:
        if self.app_origin and self.app_origin.startswith("http://"):
            local = urlsplit(self.app_origin).hostname in ("localhost", "127.0.0.1")
            if self.app_env == "production" or not local:
                raise ValueError("APP_ORIGIN must use https, except for local development")
        return self

    @property
    def secure_cookies(self) -> bool:
        return not (self.app_origin or "").startswith("http://")

    @property
    def sign_in_configured(self) -> bool:
        secret = self.session_secret.get_secret_value() if self.session_secret else ""
        return bool(
            self.app_origin
            and self.google_client_id
            and self.google_client_secret
            and self.google_client_secret.get_secret_value()
            and len(secret) >= MIN_SESSION_SECRET_LENGTH
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
