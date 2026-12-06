"""The owner's copy of the records (FR-019): one JSON document.

Rows are written as stored, with every column of their table, so that a new column
is included without further work. Nothing is worked out or checked again. A new
table has to be added here; tests/test_export_api.py fails until it is.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.db import Base
from app.entries import service as entries
from app.saved_foods import service as saved_foods
from app.targets import service as targets
from app.weight import service as weight

FORMAT = "recomp-export"
VERSION = 3  # 2 added the weights and each meal's rating; 3 the saved foods


def _plain(value: object) -> object:
    # Decimals travel as strings, so that no reader rounds them (docs/DATA-MODEL.md).
    if isinstance(value, Decimal | UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.astimezone(entries.ZONE).isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def _record(row: Base) -> dict[str, Any]:
    return {column.name: _plain(getattr(row, column.name)) for column in row.__table__.columns}


def build(db: Session, now: datetime) -> dict[str, Any]:
    """Run inside one repeatable-read transaction, so that the parts agree."""
    meals = [
        _record(meal) | {"items": [_record(item) for item in items]}
        for meal, items in entries.all_meals(db)
    ]
    target_rows, day_rows = targets.all_records(db)
    weight_rows = weight.all_records(db)
    foods = [
        _record(food) | {"items": [_record(item) for item in items]}
        for food, items in saved_foods.all_saved_foods(db)
    ]
    return {
        "format": FORMAT,
        "version": VERSION,
        "exported_at": _plain(now),
        "time_zone": entries.ZONE.key,
        # Lets a reader see that the file is whole. They are counted from the lists
        # below, so they cannot show that a query left rows out; the tests check that.
        "counts": {
            "meals": len(meals),
            "meal_items": sum(len(meal["items"]) for meal in meals),
            "target_sets": len(target_rows),
            "day_settings": len(day_rows),
            "weights": len(weight_rows),
            "saved_foods": len(foods),
            "saved_food_items": sum(len(food["items"]) for food in foods),
        },
        "meals": meals,
        "target_sets": [_record(row) for row in target_rows],
        "day_settings": [_record(row) for row in day_rows],
        "weights": [_record(row) for row in weight_rows],
        "saved_foods": foods,
    }
