from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import NullPool

from app.config import Settings


class Base(DeclarativeBase):
    pass


def make_engine(settings: Settings) -> Engine:
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL is not set")
    url = make_url(settings.database_url.get_secret_value())
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
    # No app-side pool: the host's pooled connection does that. Prepared statements
    # are off because transaction-mode poolers may not support them.
    return create_engine(
        url,
        poolclass=NullPool,
        connect_args={"prepare_threshold": None, "connect_timeout": 10},
        # Keeps query values, which will be personal data, out of error messages and logs.
        hide_parameters=True,
    )


class Database:
    """Creates the engine on first use, so the app can start without a database."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: Engine | None = None

    def session(self) -> Session:
        if self._engine is None:
            self._engine = make_engine(self._settings)
        return Session(self._engine)
