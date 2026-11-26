"""sign in with authenticator codes instead of Google (docs/DATA-MODEL.md)

Drops the Google account ID and adds what code sign-in needs. An existing owner row and
its sessions are kept. Downgrading fails while an owner row exists, because the Google
account ID cannot be restored. `owner` keeps the row level security set by 0003.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("uq_owner_google_sub", "owner", type_="unique")
    op.drop_column("owner", "google_sub")
    op.add_column("owner", sa.Column("last_totp_step", sa.BigInteger(), nullable=True))
    op.add_column(
        "owner",
        sa.Column("failed_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "owner", sa.Column("failed_window_started_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_check_constraint("ck_owner_failed_count", "owner", "failed_count >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_owner_failed_count", "owner", type_="check")
    op.drop_column("owner", "failed_window_started_at")
    op.drop_column("owner", "failed_count")
    op.drop_column("owner", "last_totp_step")
    op.add_column("owner", sa.Column("google_sub", sa.Text(), nullable=False))
    op.create_unique_constraint("uq_owner_google_sub", "owner", ["google_sub"])
