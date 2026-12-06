import app.ai.models  # noqa: F401
import app.entries.models  # noqa: F401  (registers the tables on Base.metadata)
import app.legacy_tables  # noqa: F401
import app.saved_foods.models  # noqa: F401
import app.targets.models  # noqa: F401
import app.weight.models  # noqa: F401
from alembic import context
from app.config import get_settings
from app.db import Base, make_engine

target_metadata = Base.metadata

if context.is_offline_mode():
    raise RuntimeError("offline migrations are not supported")

# Tests pass their own settings so they can never touch the database in .env.
settings = context.config.attributes.get("settings") or get_settings()

with make_engine(settings).connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
