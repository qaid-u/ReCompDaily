"""Streaks, XP, badges and today's comparison with the target.

Everything is worked out from the stored entries, targets and day types on each
request. Nothing here is stored, so an edit or a removal changes the result.
"""

from collections.abc import Collection
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.entries import service as entries
from app.targets import service as targets

XP_PER_LOGGED_DAY = 20
XP_PER_VALUE_ON_TARGET = 10
LEVEL_SIZE = 200
# The lowest and highest percent of the target that count as on target, both included.
ON_TARGET_PERCENT = {
    "kcal": (90, 110),
    "protein_g": (90, 130),
    "carbs_g": (80, 120),
    "fat_g": (80, 120),
}


class Streak(BaseModel):
    current: int
    best: int
    logged_today: bool


class Badge(BaseModel):
    id: str
    earned: bool
    progress: int
    goal: int


class ValueComparison(BaseModel):
    eaten: Decimal
    target: Decimal
    difference: Decimal  # never negative; `status` says which way
    status: Literal["left", "over", "on_target"]  # "on_target" here means exactly equal
    percent: int  # of the target, rounded down, at most 100


class ComparisonValues(BaseModel):
    kcal: ValueComparison
    protein_g: ValueComparison
    carbs_g: ValueComparison
    fat_g: ValueComparison


class Comparison(BaseModel):
    day_type: targets.DayType
    values: ComparisonValues


class Progress(BaseModel):
    today: date
    streak: Streak
    xp: int
    level: int
    level_xp: int
    level_size: int
    days_logged: int
    badges: list[Badge]
    comparison: Comparison | None  # None when today has no target


def _on_target(total: Decimal, target: Decimal, value: str) -> bool:
    lowest, highest = ON_TARGET_PERCENT[value]
    # No division, so the bounds are exact. A target of 0 never counts.
    return target > 0 and lowest * target <= 100 * total <= highest * target


def _values_on_target(totals: entries.Totals, target: targets.Amounts | None) -> set[str]:
    if target is None:
        return set()
    return {
        value
        for value in ON_TARGET_PERCENT
        if (goal := getattr(target, value)) is not None
        and _on_target(getattr(totals, value), goal, value)
    }


def _run_ending(day: date, logged: Collection[date]) -> int:
    length = 0
    while day - timedelta(days=length) in logged:
        length += 1
    return length


def _best_run(logged: Collection[date]) -> int:
    # Each run is counted once, from its last day.
    return max(
        (_run_ending(day, logged) for day in logged if day + timedelta(days=1) not in logged),
        default=0,
    )


def _compare(eaten: Decimal, target: Decimal) -> ValueComparison:
    if target > 0:
        percent = min(int(eaten * 100 // target), 100)
    else:
        percent = 100 if eaten > 0 else 0
    return ValueComparison(
        eaten=eaten,
        target=target,
        difference=abs(target - eaten),
        status="left" if eaten < target else "over" if eaten > target else "on_target",
        percent=percent,
    )


def _comparison(totals: entries.Totals, day: targets.DayView) -> Comparison | None:
    if day.target is None:
        return None
    values = {
        value: _compare(getattr(totals, value), getattr(day.target, value))
        for value in ON_TARGET_PERCENT
    }
    return Comparison(day_type=day.day_type, values=ComparisonValues(**values))


def _badge(badge_id: str, reached: int, goal: int) -> Badge:
    return Badge(id=badge_id, earned=reached >= goal, progress=min(reached, goal), goal=goal)


def progress(db: Session, today: date) -> Progress:
    """Run inside one repeatable-read transaction, so that the parts agree."""
    # Meals are read first, as everywhere: a downgrade locks the tables in this order.
    totals = entries.totals_by_day(db, today)
    days = targets.day_views(db, {*totals, today})

    # Targets are judged only once a day is over.
    on_target = [
        _values_on_target(total, days[day].target) for day, total in totals.items() if day < today
    ]
    protein_days = sum("protein_g" in met for met in on_target)
    full_days = sum(len(met) == len(ON_TARGET_PERCENT) for met in on_target)
    xp = XP_PER_LOGGED_DAY * len(totals) + XP_PER_VALUE_ON_TARGET * sum(map(len, on_target))

    logged_today = today in totals
    # Until today has an entry, the streak that ended yesterday still stands.
    current = _run_ending(today if logged_today else today - timedelta(days=1), totals)
    best = _best_run(totals)

    return Progress(
        today=today,
        streak=Streak(current=current, best=best, logged_today=logged_today),
        xp=xp,
        level=1 + xp // LEVEL_SIZE,
        level_xp=xp % LEVEL_SIZE,
        level_size=LEVEL_SIZE,
        days_logged=len(totals),
        badges=[
            _badge("first_meal", len(totals), 1),
            _badge("streak_3", best, 3),
            _badge("streak_7", best, 7),
            _badge("streak_30", best, 30),
            _badge("protein_day", protein_days, 1),
            _badge("full_day", full_days, 1),
            _badge("full_days_10", full_days, 10),
        ],
        comparison=_comparison(totals.get(today, entries.NO_TOTALS), days[today]),
    )
