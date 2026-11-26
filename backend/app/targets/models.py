"""Tables from migration 0005. Their check constraints are defined there."""

from datetime import date
from decimal import Decimal

from sqlalchemy import Numeric, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _amount() -> Mapped[Decimal | None]:
    return mapped_column(Numeric(8, 2))


class TargetSet(Base):
    __tablename__ = "target_set"

    effective_from: Mapped[date] = mapped_column(primary_key=True)
    formula_version: Mapped[str] = mapped_column(Text)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    height_cm: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    other_inputs: Mapped[dict[str, object]] = mapped_column(JSONB)
    # Calculated. All empty only when no target could be calculated.
    gym_kcal: Mapped[Decimal | None] = _amount()
    gym_protein_g: Mapped[Decimal | None] = _amount()
    gym_carbs_g: Mapped[Decimal | None] = _amount()
    gym_fat_g: Mapped[Decimal | None] = _amount()
    rest_kcal: Mapped[Decimal | None] = _amount()
    rest_protein_g: Mapped[Decimal | None] = _amount()
    rest_carbs_g: Mapped[Decimal | None] = _amount()
    rest_fat_g: Mapped[Decimal | None] = _amount()
    # The owner's overrides. Empty means the calculated value applies.
    gym_override_kcal: Mapped[Decimal | None] = _amount()
    gym_override_protein_g: Mapped[Decimal | None] = _amount()
    gym_override_carbs_g: Mapped[Decimal | None] = _amount()
    gym_override_fat_g: Mapped[Decimal | None] = _amount()
    rest_override_kcal: Mapped[Decimal | None] = _amount()
    rest_override_protein_g: Mapped[Decimal | None] = _amount()
    rest_override_carbs_g: Mapped[Decimal | None] = _amount()
    rest_override_fat_g: Mapped[Decimal | None] = _amount()


class DaySetting(Base):
    """No row means a rest day."""

    __tablename__ = "day_setting"

    local_date: Mapped[date] = mapped_column(primary_key=True)
    day_type: Mapped[str] = mapped_column(Text)
