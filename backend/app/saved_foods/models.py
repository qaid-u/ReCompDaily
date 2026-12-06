"""Tables from migration 0009. Their check constraints are defined there."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _id() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))


def _amount() -> Mapped[Decimal]:
    return mapped_column(Numeric(8, 2))


class SavedFood(Base):
    __tablename__ = "saved_food"

    id: Mapped[uuid.UUID] = _id()
    name: Mapped[str] = mapped_column(String(100))
    name_key: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SavedFoodItem(Base):
    __tablename__ = "saved_food_item"
    __table_args__ = (
        Index("ix_saved_food_item_saved_food_id_position", "saved_food_id", "position"),
    )

    id: Mapped[uuid.UUID] = _id()
    saved_food_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("saved_food.id", ondelete="RESTRICT")
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    name: Mapped[str] = mapped_column(String(100))
    quantity: Mapped[Decimal] = _amount()
    unit: Mapped[str] = mapped_column(String(20))
    kcal: Mapped[Decimal] = _amount()
    protein_g: Mapped[Decimal] = _amount()
    carbs_g: Mapped[Decimal] = _amount()
    fat_g: Mapped[Decimal] = _amount()
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
