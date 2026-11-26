"""row level security and no access for Supabase's public API roles (docs/adr/0002)

A second barrier in case Supabase's Data API is turned on. No policies are added,
so only the tables' owner, which the app connects as, can use the rows.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-26
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ("alembic_version", "owner", "auth_session")
# These roles exist on Supabase, not on plain PostgreSQL.
API_ROLES = ("anon", "authenticated")


def upgrade() -> None:
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    for role in API_ROLES:
        # The default privileges apply to objects later created by the migration role.
        op.execute(f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT FROM pg_roles WHERE rolname = '{role}') THEN
                    REVOKE ALL ON TABLE {", ".join(TABLES)} FROM {role};
                    ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {role};
                    ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {role};
                    ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON FUNCTIONS FROM {role};
                END IF;
            END
            $$
        """)  # noqa: S608 (only the constant names above are inserted)


def downgrade() -> None:
    """Turns row level security off. Revoked access is deliberately not given back."""
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
