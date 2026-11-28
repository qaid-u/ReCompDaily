"""meal and meal_item tables (docs/DATA-MODEL.md)

Downgrading fails while either table has rows, so that it never deletes food records.

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-27
"""

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VALUES = ("kcal", "protein_g", "carbs_g", "fat_g")


def _id() -> sa.Column[Any]:
    return sa.Column(
        "id", postgresql.UUID(), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )


def _timestamp(name: str, nullable: bool = False) -> sa.Column[Any]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "meal",
        _id(),
        _timestamp("logged_at"),
        sa.Column("local_date", sa.Date(), nullable=False),
        _timestamp("created_at"),
        _timestamp("deleted_at", nullable=True),
        # A meal's day is its date in Malaysia, also when it is backdated.
        sa.CheckConstraint(
            "local_date = (logged_at AT TIME ZONE 'Asia/Kuala_Lumpur')::date",
            name="ck_meal_local_date",
        ),
    )
    op.create_index(
        "ix_meal_local_date_logged_at",
        "meal",
        ["local_date", "logged_at"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "meal_item",
        _id(),
        sa.Column(
            "meal_id",
            postgresql.UUID(),
            sa.ForeignKey("meal.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Numeric(8, 2), nullable=False),
        sa.Column("unit", sa.String(20), nullable=False),
        *(sa.Column(value, sa.Numeric(8, 2), nullable=False) for value in VALUES),
        sa.Column("source", sa.Text(), nullable=False),
        _timestamp("deleted_at", nullable=True),
        sa.CheckConstraint("position >= 0", name="ck_meal_item_position"),
        sa.CheckConstraint("btrim(name) <> ''", name="ck_meal_item_name"),
        sa.CheckConstraint("btrim(unit) <> ''", name="ck_meal_item_unit"),
        # The upper bounds also reject NaN, which Postgres sorts above every number.
        sa.CheckConstraint("quantity > 0 AND quantity <= 999999.99", name="ck_meal_item_quantity"),
        *(
            sa.CheckConstraint(f"{value} BETWEEN 0 AND 999999.99", name=f"ck_meal_item_{value}")
            for value in VALUES
        ),
        sa.CheckConstraint("source IN ('manual', 'ai', 'saved')", name="ck_meal_item_source"),
    )
    op.create_index("ix_meal_item_meal_id_position", "meal_item", ["meal_id", "position"])
    # Required for every table (docs/adr/0002). No policies: only the owner role gets in.
    for table in ("meal", "meal_item"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    # Waits for saves in progress and holds off new ones, so that the check below sees
    # every row. The app takes these tables in this order too, which avoids deadlocks.
    op.execute("LOCK TABLE meal, meal_item IN ACCESS EXCLUSIVE MODE")
    for table in ("meal", "meal_item"):
        op.execute(
            f"""
            DO $$ BEGIN
                IF EXISTS (SELECT 1 FROM {table}) THEN
                    RAISE EXCEPTION '{table} has rows; downgrading would delete them';
                END IF;
            END $$
            """  # noqa: S608  (fixed table names)
        )
    op.drop_table("meal_item")
    op.drop_table("meal")
