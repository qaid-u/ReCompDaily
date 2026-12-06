"""saved_food and saved_food_item tables (docs/DATA-MODEL.md, FR-015)

Downgrading fails while either table has rows, so that it never deletes saved foods.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VALUES = ("kcal", "protein_g", "carbs_g", "fat_g")


def upgrade() -> None:
    op.create_table(
        "saved_food",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(100), nullable=False),
        # The name in lower case, trimmed, with runs of spaces made one: the match rule.
        sa.Column("name_key", sa.Text(), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("btrim(name) <> ''", name="ck_saved_food_name"),
        sa.CheckConstraint("btrim(name_key) <> ''", name="ck_saved_food_name_key"),
    )
    op.create_table(
        "saved_food_item",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "saved_food_id",
            sa.Uuid(),
            sa.ForeignKey("saved_food.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Numeric(8, 2), nullable=False),
        sa.Column("unit", sa.String(20), nullable=False),
        *(sa.Column(value, sa.Numeric(8, 2), nullable=False) for value in VALUES),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("position >= 0", name="ck_saved_food_item_position"),
        sa.CheckConstraint("btrim(name) <> ''", name="ck_saved_food_item_name"),
        sa.CheckConstraint("btrim(unit) <> ''", name="ck_saved_food_item_unit"),
        # The upper bounds also reject NaN, which Postgres sorts above every number.
        sa.CheckConstraint(
            "quantity > 0 AND quantity <= 999999.99", name="ck_saved_food_item_quantity"
        ),
        *(
            sa.CheckConstraint(
                f"{value} BETWEEN 0 AND 999999.99", name=f"ck_saved_food_item_{value}"
            )
            for value in VALUES
        ),
    )
    op.create_index(
        "ix_saved_food_item_saved_food_id_position",
        "saved_food_item",
        ["saved_food_id", "position"],
    )
    # Required for every table (docs/adr/0002). No policies: only the owner role gets in.
    for table in ("saved_food", "saved_food_item"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    # Waits for saves in progress and holds off new ones, so that the check sees every row.
    op.execute("LOCK TABLE saved_food, saved_food_item IN ACCESS EXCLUSIVE MODE")
    for table in ("saved_food", "saved_food_item"):
        op.execute(
            f"""
            DO $$ BEGIN
                IF EXISTS (SELECT 1 FROM {table}) THEN
                    RAISE EXCEPTION '{table} has rows; downgrading would delete them';
                END IF;
            END $$
            """  # noqa: S608  (fixed table names)
        )
    op.drop_table("saved_food_item")
    op.drop_table("saved_food")
