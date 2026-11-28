"""Food entries (FR-005, FR-007). The app calls them meals.

Totals are worked out here from the stored item values and are never stored or
accepted from a client.
"""

import unicodedata
from collections.abc import Sequence
from datetime import date, datetime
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
)
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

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
Quantity = Annotated[Decimal, Field(gt=0, le=Decimal("999999.99"), decimal_places=2)]
Amount = Annotated[Decimal, Field(ge=0, le=Decimal("999999.99"), decimal_places=2)]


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


class Totals(BaseModel):
    kcal: Decimal
    protein_g: Decimal
    carbs_g: Decimal
    fat_g: Decimal


class MealView(BaseModel):
    id: UUID
    logged_at: datetime
    local_date: date
    items: list[Item]
    totals: Totals


class DayMeals(BaseModel):
    date: date
    meals: list[MealView]
    totals: Totals


class IdReused(Exception):
    """The ID belongs to an entry with other content, or to a removed one."""


def _totals(parts: Sequence[Item] | Sequence[Totals]) -> Totals:
    return Totals(
        **{
            value: sum((getattr(part, value) for part in parts), Decimal("0.00"))
            for value in VALUES
        }
    )


def _views(db: Session, meals: Sequence[Meal]) -> list[MealView]:
    items: dict[UUID, list[Item]] = {meal.id: [] for meal in meals}
    rows = db.scalars(
        select(MealItem)
        .where(MealItem.meal_id.in_(items), MealItem.deleted_at.is_(None))
        .order_by(MealItem.meal_id, MealItem.position)
    )
    for row in rows:
        # Stored rows are not checked again: a later, stricter rule must not hide them.
        items[row.meal_id].append(
            Item.model_construct(**{field: getattr(row, field) for field in ITEM_FIELDS})
        )
    return [
        MealView(
            id=meal.id,
            logged_at=meal.logged_at.astimezone(ZONE),
            local_date=meal.local_date,
            items=items[meal.id],
            totals=_totals(items[meal.id]),
        )
        for meal in meals
    ]


def create_meal(db: Session, new: NewMeal, now: datetime) -> tuple[MealView, bool]:
    """Returns the entry and whether this call stored it. Run inside one transaction."""
    # If the same ID is being saved at this moment, this waits for that save to finish.
    inserted = db.execute(
        insert(Meal)
        .values(
            id=new.id,
            logged_at=now,
            local_date=now.astimezone(ZONE).date(),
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
    if inserted is None and (meal.deleted_at is not None or view.items != new.items):
        raise IdReused
    return view, inserted is not None


def day_meals(db: Session, day: date) -> DayMeals:
    meals = db.scalars(
        select(Meal)
        .where(Meal.local_date == day, Meal.deleted_at.is_(None))
        .order_by(Meal.logged_at, Meal.created_at, Meal.id)
    ).all()
    views = _views(db, meals)
    return DayMeals(date=day, meals=views, totals=_totals([view.totals for view in views]))
