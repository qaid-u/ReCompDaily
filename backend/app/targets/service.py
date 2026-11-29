"""Saved targets and day types (FR-002 to FR-004).

A save writes the whole of today's target set: the inputs and every override that
should apply. Leaving an override out returns that value to the calculated one.
Rows for earlier days are never written, so past days keep their targets.
"""

from bisect import bisect_right
from collections.abc import Collection
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.amounts import Amount
from app.targets.calculation import (
    FORMULA_VERSION,
    NoCalculatedTarget,
    TargetInputs,
    Targets,
    calculate_targets,
)
from app.targets.models import DaySetting, TargetSet

DayType = Literal["gym", "rest"]
DAY_TYPES: tuple[DayType, ...] = ("gym", "rest")
VALUES = ("kcal", "protein_g", "carbs_g", "fat_g")


class Amounts(BaseModel):
    """Overrides, or what applies once they are merged. None means "not set"."""

    model_config = ConfigDict(extra="forbid")

    kcal: Amount | None = None
    protein_g: Amount | None = None
    carbs_g: Amount | None = None
    fat_g: Amount | None = None


class ByDayType(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gym: Amounts = Field(default_factory=Amounts)
    rest: Amounts = Field(default_factory=Amounts)


class TargetSave(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inputs: TargetInputs
    overrides: ByDayType = Field(default_factory=ByDayType)


class TargetView(BaseModel):
    effective_from: date
    formula_version: str
    inputs: dict[str, object]
    calculated: ByDayType | None
    overrides: ByDayType
    effective: ByDayType
    weekly_average_kcal: Decimal
    # True when the calorie minimum applied, so the chosen loss rate will not be met.
    floor_applied: bool


class DayView(BaseModel):
    date: date
    day_type: DayType
    # None before the first target.
    target: Amounts | None


class OverrideRequired(Exception):
    """No target can be calculated from these inputs and some override is missing."""

    def __init__(self, missing: list[str]) -> None:
        super().__init__("override required")
        self.missing = missing


def _try_calculate(inputs: TargetInputs) -> Targets | None:
    try:
        return calculate_targets(inputs)
    except NoCalculatedTarget:
        return None


def save_targets(db: Session, save: TargetSave, today: date) -> TargetView:
    calculated = _try_calculate(save.inputs)
    columns: dict[str, object] = {}
    missing: list[str] = []
    for day in DAY_TYPES:
        override: Amounts = getattr(save.overrides, day)
        for value in VALUES:
            columns[f"{day}_{value}"] = (
                getattr(getattr(calculated, day), value) if calculated else None
            )
            columns[f"{day}_override_{value}"] = getattr(override, value)
            if calculated is None and getattr(override, value) is None:
                missing.append(f"overrides.{day}.{value}")
    if missing:
        raise OverrideRequired(missing)

    columns |= {
        "formula_version": FORMULA_VERSION,
        "weight_kg": save.inputs.weight_kg,
        "height_cm": save.inputs.height_cm,
        "other_inputs": save.inputs.model_dump(mode="json", exclude={"weight_kg", "height_cm"}),
    }
    # One statement, so that two devices saving at once cannot collide: the last one wins.
    db.execute(
        insert(TargetSet)
        .values(effective_from=today, **columns)
        .on_conflict_do_update(index_elements=[TargetSet.effective_from], set_=columns)
    )
    view = target_view(db, today)
    assert view is not None  # noqa: S101  (the row was just written)
    return view


def _target_row(db: Session, day: date) -> TargetSet | None:
    return db.scalars(
        select(TargetSet)
        .where(TargetSet.effective_from <= day)
        .order_by(TargetSet.effective_from.desc())
        .limit(1)
    ).first()


def _amounts(row: TargetSet, prefix: str) -> Amounts:
    return Amounts(**{value: getattr(row, f"{prefix}{value}") for value in VALUES})


def _effective(row: TargetSet, day: str) -> Amounts:
    chosen = {}
    for value in VALUES:
        override = getattr(row, f"{day}_override_{value}")
        chosen[value] = getattr(row, f"{day}_{value}") if override is None else override
    return Amounts(**chosen)


def target_view(db: Session, day: date) -> TargetView | None:
    """The target set that applies on `day`, or None before the first one."""
    row = _target_row(db, day)
    if row is None:
        return None
    inputs: dict[str, object] = {
        "weight_kg": str(row.weight_kg),
        "height_cm": str(row.height_cm),
        **row.other_inputs,
    }
    has_calculated = row.gym_kcal is not None
    floor_applied = False
    # The flag is not stored. It can only be worked out with the rules that made the row.
    if has_calculated and row.formula_version == FORMULA_VERSION:
        result = _try_calculate(TargetInputs.model_validate(inputs))
        floor_applied = result is not None and result.floor_applied
    effective = ByDayType(gym=_effective(row, "gym"), rest=_effective(row, "rest"))
    days = int(str(row.other_inputs["training_days_per_week"]))
    assert effective.gym.kcal is not None and effective.rest.kcal is not None  # noqa: S101
    average = (days * effective.gym.kcal + (7 - days) * effective.rest.kcal) / 7
    return TargetView(
        effective_from=row.effective_from,
        formula_version=row.formula_version,
        inputs=inputs,
        calculated=ByDayType(gym=_amounts(row, "gym_"), rest=_amounts(row, "rest_"))
        if has_calculated
        else None,
        overrides=ByDayType(
            gym=_amounts(row, "gym_override_"), rest=_amounts(row, "rest_override_")
        ),
        effective=effective,
        weekly_average_kcal=average.quantize(Decimal(1), rounding="ROUND_HALF_UP"),
        floor_applied=floor_applied,
    )


def all_records(db: Session) -> tuple[list[TargetSet], list[DaySetting]]:
    """The whole target history and every stored day type, oldest first."""
    target_sets = db.scalars(select(TargetSet).order_by(TargetSet.effective_from))
    day_settings = db.scalars(select(DaySetting).order_by(DaySetting.local_date))
    return list(target_sets), list(day_settings)


def gym_days(db: Session, first: date, last: date) -> list[date]:
    """The gym days from `first` to `last`, in order."""
    days = db.scalars(
        select(DaySetting.local_date)
        .where(DaySetting.day_type == "gym", DaySetting.local_date.between(first, last))
        .order_by(DaySetting.local_date)
    )
    return list(days)


def _day(day: date, setting: DaySetting | None, row: TargetSet | None) -> DayView:
    day_type: DayType = "gym" if setting is not None and setting.day_type == "gym" else "rest"
    return DayView(
        date=day, day_type=day_type, target=None if row is None else _effective(row, day_type)
    )


def day_view(db: Session, day: date) -> DayView:
    return _day(day, db.get(DaySetting, day), _target_row(db, day))


def day_views(db: Session, days: Collection[date]) -> dict[date, DayView]:
    """`day_view` for many days at once, with one query per table."""
    target_sets, day_settings = all_records(db)  # both are in date order
    starts = [row.effective_from for row in target_sets]
    settings = {setting.local_date: setting for setting in day_settings}
    views = {}
    for day in days:
        started = bisect_right(starts, day)  # how many target sets had started by `day`
        row = target_sets[started - 1] if started else None
        views[day] = _day(day, settings.get(day), row)
    return views


def set_day_type(db: Session, day: date, day_type: DayType) -> DayView:
    db.execute(
        insert(DaySetting)
        .values(local_date=day, day_type=day_type)
        .on_conflict_do_update(index_elements=[DaySetting.local_date], set_={"day_type": day_type})
    )
    return day_view(db, day)
