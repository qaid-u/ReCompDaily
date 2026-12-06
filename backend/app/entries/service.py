"""Food entries (FR-005 to FR-007). The app calls them meals.

Totals are worked out here from the stored item values and are never stored or
accepted from a client. Nothing is deleted: removing an entry or an item only sets
its deleted_at.
"""

import unicodedata
from collections.abc import Sequence
from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import (
    UUID4,
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.amounts import Amount, PlainNumber
from app.entries.models import Meal, MealItem

# The database check on meal.local_date names the same zone.
ZONE = ZoneInfo("Asia/Kuala_Lumpur")
MAX_ITEMS = 20
VALUES = ("kcal", "protein_g", "carbs_g", "fat_g")
ITEM_FIELDS = ("name", "quantity", "unit", *VALUES)


def _plain_text(value: str) -> str:
    # Postgres cannot store NUL, and no name or unit needs a control character.
    if any(unicodedata.category(character) in ("Cc", "Cs") for character in value):
        raise ValueError("must not contain control characters")
    return value


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(_plain_text),
]
Unit = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=20),
    AfterValidator(_plain_text),
]
# Two decimal places and this upper bound match the numeric(8,2) columns.
Quantity = Annotated[Decimal, Field(gt=0, le=Decimal("999999.99"), decimal_places=2), PlainNumber]


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    quantity: Quantity
    unit: Unit
    kcal: Amount
    protein_g: Amount
    carbs_g: Amount
    fat_g: Amount


class NewMeal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Made by the browser, so that sending the same save twice stores one entry.
    id: UUID4
    items: list[Item] = Field(min_length=1, max_length=MAX_ITEMS)
    # A past day to add to (FR-017). Without it, or for today, the server's time is used.
    day: date | None = None


class EditedItem(Item):
    # A kept item's ID, or one the browser made for an added item.
    id: UUID4


class MealEdit(BaseModel):
    """Every item the entry should have after the edit, in order."""

    model_config = ConfigDict(extra="forbid")

    items: list[EditedItem] = Field(min_length=1, max_length=MAX_ITEMS)

    @field_validator("items")
    @classmethod
    def _each_item_once(cls, items: list[EditedItem]) -> list[EditedItem]:
        if len({item.id for item in items}) != len(items):
            raise ValueError("an item is listed twice")
        return items


class RatingSave(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Must be sent; null clears the rating. Only a whole JSON number is accepted.
    rating: Annotated[int, Field(strict=True, ge=1, le=5)] | None


class ItemView(Item):
    id: UUID


class Totals(BaseModel):
    kcal: Decimal
    protein_g: Decimal
    carbs_g: Decimal
    fat_g: Decimal


NO_TOTALS = Totals(**dict.fromkeys(VALUES, Decimal("0.00")))


class MealView(BaseModel):
    id: UUID
    logged_at: datetime
    local_date: date
    items: list[ItemView]
    totals: Totals
    rating: int | None  # 1 to 5, or None when not rated


class DayMeals(BaseModel):
    date: date
    meals: list[MealView]
    totals: Totals


class MonthView(BaseModel):
    month: str
    logged: list[date]  # days with at least one meal that is not removed
    gym: list[date]


class IdReused(Exception):
    """The ID belongs to an entry with other content, or to a removed one."""


class MealNotFound(Exception):
    """There is no such entry, or it was removed."""


class ItemIdTaken(Exception):
    """An item ID belongs to another entry."""


def _content(items: Sequence[Item]) -> list[tuple[object, ...]]:
    return [tuple(getattr(item, field) for field in ITEM_FIELDS) for item in items]


def _totals(parts: Sequence[Item] | Sequence[Totals] | Sequence[MealItem]) -> Totals:
    return Totals(
        **{
            value: sum((getattr(part, value) for part in parts), Decimal("0.00"))
            for value in VALUES
        }
    )


def _views(db: Session, meals: Sequence[Meal]) -> list[MealView]:
    items: dict[UUID, list[ItemView]] = {meal.id: [] for meal in meals}
    rows = db.scalars(
        select(MealItem)
        .where(MealItem.meal_id.in_(items), MealItem.deleted_at.is_(None))
        .order_by(MealItem.meal_id, MealItem.position)
    )
    for row in rows:
        # Stored rows are not checked again: a later, stricter rule must not hide them.
        stored = {field: getattr(row, field) for field in ("id", *ITEM_FIELDS)}
        items[row.meal_id].append(ItemView.model_construct(**stored))
    return [
        MealView(
            id=meal.id,
            logged_at=meal.logged_at.astimezone(ZONE),
            local_date=meal.local_date,
            items=items[meal.id],
            totals=_totals(items[meal.id]),
            rating=meal.rating,
        )
        for meal in meals
    ]


def create_meal(db: Session, new: NewMeal, now: datetime) -> tuple[MealView, bool]:
    """Returns the entry and whether this call stored it. Run inside one transaction.

    An entry for a past day is stored at 12:00 on that day; the caller refuses future days.
    """
    logged = now
    if new.day is not None and new.day < now.date():
        logged = datetime.combine(new.day, time(12), ZONE)
    # If the same ID is being saved at this moment, this waits for that save to finish.
    inserted = db.execute(
        insert(Meal)
        .values(
            id=new.id,
            logged_at=logged,
            local_date=logged.astimezone(ZONE).date(),
            created_at=now,
        )
        .on_conflict_do_nothing(index_elements=[Meal.id])
        .returning(Meal.id)
    ).first()
    if inserted is not None:
        db.add_all(
            MealItem(meal_id=new.id, position=position, source="manual", **item.model_dump())
            for position, item in enumerate(new.items)
        )
        db.flush()
        db.expire_all()  # so that the reply shows what the database stored
    meal = db.scalars(select(Meal).where(Meal.id == new.id)).one()
    view = _views(db, [meal])[0]
    if inserted is None and (
        meal.deleted_at is not None or _content(view.items) != _content(new.items)
    ):
        raise IdReused
    return view, inserted is not None


def _locked_meal(db: Session, meal_id: UUID) -> Meal:
    """The entry, held until the transaction ends so that changes to it take turns."""
    meal = db.scalars(select(Meal).where(Meal.id == meal_id).with_for_update()).one_or_none()
    if meal is None:
        raise MealNotFound
    return meal


def read_meal(db: Session, meal_id: UUID) -> MealView:
    meal = db.scalars(select(Meal).where(Meal.id == meal_id)).one_or_none()
    if meal is None or meal.deleted_at is not None:
        raise MealNotFound
    return _views(db, [meal])[0]


def edit_meal(db: Session, meal_id: UUID, edit: MealEdit, now: datetime) -> MealView:
    """Replaces the entry's items; its time and day stay. Run inside one transaction.

    The last edit wins: one that lists an item removed in the meantime brings it back.
    """
    meal = _locked_meal(db, meal_id)
    if meal.deleted_at is not None:
        raise MealNotFound
    rows = {row.id: row for row in db.scalars(select(MealItem).where(MealItem.meal_id == meal_id))}
    added = [item.id for item in edit.items if item.id not in rows]
    if added and db.scalars(select(MealItem.id).where(MealItem.id.in_(added))).first():
        raise ItemIdTaken
    for position, item in enumerate(edit.items):
        values = item.model_dump(exclude={"id"}) | {"position": position, "deleted_at": None}
        row = rows.pop(item.id, None)
        if row is None:
            db.add(MealItem(id=item.id, meal_id=meal_id, source="manual", **values))
        else:
            for column, value in values.items():
                setattr(row, column, value)
    for row in rows.values():  # the items the edit leaves out
        row.deleted_at = row.deleted_at or now
    db.flush()
    db.expire_all()  # so that the reply shows what the database stored
    return _views(db, [meal])[0]


def rate_meal(db: Session, meal_id: UUID, rating: int | None) -> MealView:
    """Sets or clears the entry's rating and nothing else. Run inside one transaction."""
    meal = _locked_meal(db, meal_id)
    if meal.deleted_at is not None:
        raise MealNotFound
    meal.rating = rating
    db.flush()
    return _views(db, [meal])[0]


def remove_meal(db: Session, meal_id: UUID, now: datetime) -> None:
    """Hides the entry and keeps it. Removing it again changes nothing."""
    meal = _locked_meal(db, meal_id)
    meal.deleted_at = meal.deleted_at or now


def all_meals(db: Session) -> list[tuple[Meal, list[MealItem]]]:
    """Every stored entry and item, removed ones too, for the export (FR-019)."""
    # Meals are read first, as everywhere: a downgrade locks the tables in this order.
    meals = db.scalars(select(Meal).order_by(Meal.logged_at, Meal.created_at, Meal.id)).all()
    items: dict[UUID, list[MealItem]] = {}
    for item in db.scalars(select(MealItem).order_by(MealItem.position, MealItem.id)):
        items.setdefault(item.meal_id, []).append(item)
    return [(meal, items.get(meal.id, [])) for meal in meals]


def totals_by_day(db: Session, last_day: date) -> dict[date, Totals]:
    """The totals of every day up to `last_day` that has an entry which is not removed."""
    # One query for all days. The outer join keeps an entry's day even without items.
    rows = db.execute(
        select(Meal.local_date, MealItem)
        .outerjoin(MealItem, (MealItem.meal_id == Meal.id) & MealItem.deleted_at.is_(None))
        .where(Meal.deleted_at.is_(None), Meal.local_date <= last_day)
    )
    items: dict[date, list[MealItem]] = {}
    for day, item in rows:
        found = items.setdefault(day, [])
        if item is not None:
            found.append(item)
    return {day: _totals(found) for day, found in items.items()}


def logged_days(db: Session, first: date, last: date) -> list[date]:
    """The days from `first` to `last` that have an entry which is not removed, in order."""
    days = db.scalars(
        select(Meal.local_date)
        .where(Meal.deleted_at.is_(None), Meal.local_date.between(first, last))
        .distinct()
        .order_by(Meal.local_date)
    )
    return list(days)


def day_meals(db: Session, day: date) -> DayMeals:
    meals = db.scalars(
        select(Meal)
        .where(Meal.local_date == day, Meal.deleted_at.is_(None))
        .order_by(Meal.logged_at, Meal.created_at, Meal.id)
    ).all()
    views = _views(db, meals)
    return DayMeals(date=day, meals=views, totals=_totals([view.totals for view in views]))
