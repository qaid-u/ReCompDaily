"""Tables from migration 0006, and meal.rating from 0007.

Their check constraints are defined in those migrations.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _id() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))


def _amount() -> Mapped[Decimal]:
    return mapped_column(Numeric(8, 2))


class Meal(Base):
    __tablename__ = "meal"
    __table_args__ = (
        Index(
            "ix_meal_local_date_logged_at",
            "local_date",
            "logged_at",
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = _id()
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    local_date: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rating: Mapped[int | None] = mapped_column(SmallInteger)


class MealItem(Base):
    __tablename__ = "meal_item"
    __table_args__ = (Index("ix_meal_item_meal_id_position", "meal_id", "position"),)

    id: Mapped[uuid.UUID] = _id()
    meal_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("meal.id", ondelete="RESTRICT"))
    position: Mapped[int] = mapped_column(SmallInteger)
    name: Mapped[str] = mapped_column(String(100))
    quantity: Mapped[Decimal] = _amount()
    unit: Mapped[str] = mapped_column(String(20))
    kcal: Mapped[Decimal] = _amount()
    protein_g: Mapped[Decimal] = _amount()
    carbs_g: Mapped[Decimal] = _amount()
    fat_g: Mapped[Decimal] = _amount()
    source: Mapped[str] = mapped_column(Text)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
