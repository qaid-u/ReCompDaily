"""The table from migration 0007. Its check constraint is defined there."""

from datetime import date
from decimal import Decimal

from sqlalchemy import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class WeightLog(Base):
    __tablename__ = "weight_log"

    local_date: Mapped[date] = mapped_column(primary_key=True)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 2))
