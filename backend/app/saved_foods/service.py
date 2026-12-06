"""Saved foods (FR-015, FR-016): meals kept for reuse.

A saved food is a copy of items. A meal made from one copies the items again in the
browser, so editing either never changes the other. Nothing here calls the AI.
"""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.entries.service import MAX_ITEMS, VALUES, Item, ItemView, Name, Totals
from app.saved_foods.models import SavedFood, SavedFoodItem


def name_key(name: str) -> str:
    """The match rule: lower case, trimmed, runs of whitespace made one space."""
    return " ".join(name.split()).lower()


class NewSavedFood(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    items: list[Item] = Field(min_length=1, max_length=MAX_ITEMS)


class SavedFoodView(BaseModel):
    id: UUID
    name: str
    name_key: str
    items: list[ItemView]
    totals: Totals


class NameTaken(Exception):
    """A saved food already has this name under the match rule."""


def _view(food: SavedFood, rows: Sequence[SavedFoodItem]) -> SavedFoodView:
    # Stored rows are not checked again: a later, stricter rule must not hide them.
    items = [
        ItemView.model_construct(
            **{field: getattr(row, field) for field in ("id", "name", "quantity", "unit", *VALUES)}
        )
        for row in rows
    ]
    totals = {value: sum((getattr(i, value) for i in items), Decimal("0.00")) for value in VALUES}
    return SavedFoodView(
        id=food.id, name=food.name, name_key=food.name_key, items=items, totals=Totals(**totals)
    )


def _active_items(db: Session, ids: Sequence[UUID]) -> dict[UUID, list[SavedFoodItem]]:
    found: dict[UUID, list[SavedFoodItem]] = {id_: [] for id_ in ids}
    rows = db.scalars(
        select(SavedFoodItem)
        .where(SavedFoodItem.saved_food_id.in_(ids), SavedFoodItem.deleted_at.is_(None))
        .order_by(SavedFoodItem.saved_food_id, SavedFoodItem.position)
    )
    for row in rows:
        found[row.saved_food_id].append(row)
    return found


def create_saved_food(db: Session, new: NewSavedFood, now: datetime) -> SavedFoodView:
    """Run inside one transaction. A name taken at the same moment waits, then fails."""
    inserted = db.execute(
        insert(SavedFood)
        .values(name=new.name, name_key=name_key(new.name), created_at=now)
        .on_conflict_do_nothing(index_elements=[SavedFood.name_key])
        .returning(SavedFood.id)
    ).scalar_one_or_none()
    if inserted is None:
        raise NameTaken
    db.add_all(
        SavedFoodItem(saved_food_id=inserted, position=position, **item.model_dump())
        for position, item in enumerate(new.items)
    )
    db.flush()
    db.expire_all()  # so that the reply shows what the database stored
    food = db.scalars(select(SavedFood).where(SavedFood.id == inserted)).one()
    return _view(food, _active_items(db, [inserted])[inserted])


def list_saved_foods(db: Session) -> list[SavedFoodView]:
    """Every saved food in name order, for the list and the exact-name match."""
    foods = db.scalars(select(SavedFood).order_by(SavedFood.name_key, SavedFood.id)).all()
    items = _active_items(db, [food.id for food in foods])
    return [_view(food, items[food.id]) for food in foods]


def all_saved_foods(db: Session) -> list[tuple[SavedFood, list[SavedFoodItem]]]:
    """Every stored saved food and item, removed items too, for the export (FR-019)."""
    foods = db.scalars(select(SavedFood).order_by(SavedFood.created_at, SavedFood.id)).all()
    items: dict[UUID, list[SavedFoodItem]] = {}
    for row in db.scalars(select(SavedFoodItem).order_by(SavedFoodItem.position, SavedFoodItem.id)):
        items.setdefault(row.saved_food_id, []).append(row)
    return [(food, items.get(food.id, [])) for food in foods]
