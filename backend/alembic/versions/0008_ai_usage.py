"""ai_daily_counter and ai_usage_log tables (docs/DATA-MODEL.md, FR-014)

Downgrading fails while either table has rows, so that it never deletes the record of
what was sent to the AI provider.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_daily_counter",
        sa.Column("local_date", sa.Date(), primary_key=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.CheckConstraint("attempts >= 0", name="ck_ai_daily_counter_attempts"),
    )
    op.create_table(
        "ai_usage_log",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("input_type", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("tokens_in", sa.Integer(), nullable=True),
        sa.Column("tokens_out", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.Text(), nullable=True),
        sa.CheckConstraint("input_type IN ('text', 'photo')", name="ck_ai_usage_log_input_type"),
        sa.CheckConstraint(
            "status IN ('reserved', 'ok', 'rejected', 'timeout', 'error')",
            name="ck_ai_usage_log_status",
        ),
        sa.CheckConstraint(
            "coalesce(latency_ms, 0) >= 0 AND coalesce(tokens_in, 0) >= 0"
            " AND coalesce(tokens_out, 0) >= 0",
            name="ck_ai_usage_log_counts",
        ),
    )
    # Required for every table (docs/adr/0002). No policies: only the owner role gets in.
    op.execute("ALTER TABLE ai_daily_counter ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ai_usage_log ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    # Waits for calls in progress and holds off new ones, so that the checks see every row.
    op.execute("LOCK TABLE ai_daily_counter, ai_usage_log IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """
        DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM ai_daily_counter) OR EXISTS (SELECT 1 FROM ai_usage_log) THEN
                RAISE EXCEPTION 'AI usage records exist; downgrading would delete them';
            END IF;
        END $$
        """
    )
    op.drop_table("ai_usage_log")
    op.drop_table("ai_daily_counter")
