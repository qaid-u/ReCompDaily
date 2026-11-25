"""owner and auth_session tables (docs/DATA-MODEL.md)

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-25
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _id() -> sa.Column[uuid.UUID]:
    return sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()"))


def upgrade() -> None:
    op.create_table(
        "owner",
        _id(),
        sa.Column("only_one", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("google_sub", sa.Text(), nullable=False),
        sa.CheckConstraint("only_one", name="ck_owner_only_one"),
        sa.UniqueConstraint("only_one", name="uq_owner_only_one"),
        sa.UniqueConstraint("google_sub", name="uq_owner_google_sub"),
    )
    op.create_table(
        "auth_session",
        _id(),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["owner.id"], ondelete="CASCADE", name="fk_auth_session_owner"
        ),
        sa.CheckConstraint("expires_at > created_at", name="ck_auth_session_expiry"),
        sa.UniqueConstraint("token_hash", name="uq_auth_session_token_hash"),
    )


def downgrade() -> None:
    op.drop_table("auth_session")
    op.drop_table("owner")
