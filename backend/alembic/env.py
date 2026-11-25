from alembic import context
from app.config import get_settings
from app.db import Base, make_engine

target_metadata = Base.metadata

if context.is_offline_mode():
    raise RuntimeError("offline migrations are not supported")

with make_engine(get_settings()).connect() as connection:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
