"""target_set and day_setting tables (docs/DATA-MODEL.md)

Calculated values may be empty only when no target could be calculated, and then every
override is required. Downgrading fails while either table has rows, so that it never
deletes the owner's data.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VALUES = ("kcal", "protein_g", "carbs_g", "fat_g")
CALCULATED = [f"{day}_{value}" for day in ("gym", "rest") for value in VALUES]
OVERRIDES = [f"{day}_override_{value}" for day in ("gym", "rest") for value in VALUES]


def upgrade() -> None:
    op.create_table(
        "target_set",
        sa.Column("effective_from", sa.Date(), primary_key=True),
        sa.Column("formula_version", sa.Text(), nullable=False),
        sa.Column("weight_kg", sa.Numeric(5, 2), nullable=False),
        sa.Column("height_cm", sa.Numeric(5, 2), nullable=False),
        sa.Column("other_inputs", postgresql.JSONB(), nullable=False),
        *(sa.Column(name, sa.Numeric(8, 2), nullable=True) for name in CALCULATED + OVERRIDES),
        # The upper bounds also reject NaN, which Postgres sorts above every number.
        sa.CheckConstraint("weight_kg > 0 AND weight_kg <= 999.99", name="ck_target_set_weight_kg"),
        sa.CheckConstraint("height_cm > 0 AND height_cm <= 999.99", name="ck_target_set_height_cm"),
        sa.CheckConstraint(
            "jsonb_typeof(other_inputs) = 'object'", name="ck_target_set_other_inputs"
        ),
        *(
            sa.CheckConstraint(f"{name} BETWEEN 0 AND 999999.99", name=f"ck_target_set_{name}")
            for name in CALCULATED + OVERRIDES
        ),
        sa.CheckConstraint(
            f"num_nulls({', '.join(CALCULATED)}) = 0 OR "
            f"(num_nulls({', '.join(CALCULATED)}) = {len(CALCULATED)} "
            f"AND num_nulls({', '.join(OVERRIDES)}) = 0)",
            name="ck_target_set_calculated_or_overridden",
        ),
    )
    op.create_table(
        "day_setting",
        sa.Column("local_date", sa.Date(), primary_key=True),
        sa.Column("day_type", sa.Text(), nullable=False),
        sa.CheckConstraint("day_type IN ('gym', 'rest')", name="ck_day_setting_day_type"),
    )
    # Required for every table (docs/adr/0002). No policies: only the owner role gets in.
    for table in ("target_set", "day_setting"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    # Waits for saves in progress and holds off new ones, so that the check below sees
    # every row.
    op.execute("LOCK TABLE target_set, day_setting IN ACCESS EXCLUSIVE MODE")
    for table in ("target_set", "day_setting"):
        op.execute(
            f"""
            DO $$ BEGIN
                IF EXISTS (SELECT 1 FROM {table}) THEN
                    RAISE EXCEPTION '{table} has rows; downgrading would delete them';
                END IF;
            END $$
            """  # noqa: S608  (fixed table names)
        )
    op.drop_table("day_setting")
    op.drop_table("target_set")
