"""weight_log table and meal.rating column (docs/DATA-MODEL.md)

Downgrading fails while weight_log has rows or any meal has a rating, so that it never
deletes what the owner recorded.

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-28
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "weight_log",
        sa.Column("local_date", sa.Date(), primary_key=True),
        sa.Column("weight_kg", sa.Numeric(5, 2), nullable=False),
        # The upper bound also rejects NaN, which Postgres sorts above every number.
        sa.CheckConstraint("weight_kg > 0 AND weight_kg <= 500", name="ck_weight_log_weight_kg"),
    )
    # Required for every table (docs/adr/0002). No policies: only the owner role gets in.
    op.execute("ALTER TABLE weight_log ENABLE ROW LEVEL SECURITY")
    op.add_column("meal", sa.Column("rating", sa.SmallInteger(), nullable=True))
    op.create_check_constraint("ck_meal_rating", "meal", "rating BETWEEN 1 AND 5")


def downgrade() -> None:
    # Waits for saves in progress and holds off new ones, so that the checks below see
    # every row. meal comes first, as in the app, which avoids deadlocks.
    op.execute("LOCK TABLE meal, weight_log IN ACCESS EXCLUSIVE MODE")
    op.execute(
        """
        DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM weight_log) THEN
                RAISE EXCEPTION 'weight_log has rows; downgrading would delete them';
            END IF;
            IF EXISTS (SELECT 1 FROM meal WHERE rating IS NOT NULL) THEN
                RAISE EXCEPTION 'meals have ratings; downgrading would delete them';
            END IF;
        END $$
        """
    )
    op.drop_column("meal", "rating")  # its check constraint goes with it
    op.drop_table("weight_log")
