"""Bodyweight readings and their 7-day trend (FR-018).

One reading per date; saving a date again replaces it. The trend is worked out on each
read and never stored.
"""

from collections.abc import Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.amounts import PlainNumber
from app.weight.models import WeightLog

# The calendar days a trend value covers, its own date included.
TREND_DAYS = 7

# The upper bound and the places match the database check and the numeric(5,2) column.
Weight = Annotated[Decimal, Field(gt=0, le=Decimal("500"), decimal_places=2), PlainNumber]


class WeightSave(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weight_kg: Weight


class Reading(BaseModel):
    date: date
    weight_kg: Decimal
    # The mean of the readings in the 7 calendar days ending on this date.
    trend_kg: Decimal


class Weights(BaseModel):
    today: date  # the app's date, so the browser does not have to work it out
    readings: list[Reading]  # oldest first


def all_records(db: Session) -> list[WeightLog]:
    """Every stored reading, oldest first."""
    return list(db.scalars(select(WeightLog).order_by(WeightLog.local_date)))


def _trend(rows: Sequence[WeightLog], index: int) -> Decimal:
    day = rows[index].local_date
    # With one row per date, only this row and the 6 before it can be near enough.
    # Dates are compared by difference: subtracting days from a very early date fails.
    window = [
        row.weight_kg
        for row in rows[max(0, index - TREND_DAYS + 1) : index + 1]
        if (day - row.local_date).days < TREND_DAYS
    ]
    mean = sum(window, Decimal(0)) / len(window)
    return mean.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def weights(db: Session, today: date) -> Weights:
    rows = all_records(db)
    return Weights(
        today=today,
        readings=[
            Reading(date=row.local_date, weight_kg=row.weight_kg, trend_kg=_trend(rows, index))
            for index, row in enumerate(rows)
        ],
    )


def save_weight(db: Session, day: date, weight_kg: Decimal) -> None:
    # One statement, so that two devices saving at once cannot collide: the last one wins.
    db.execute(
        insert(WeightLog)
        .values(local_date=day, weight_kg=weight_kg)
        .on_conflict_do_update(index_elements=[WeightLog.local_date], set_={"weight_kg": weight_kg})
    )
