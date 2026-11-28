"""A downgrade must not delete a record that is being saved while it runs."""

import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from datetime import datetime

import pytest
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from alembic import command
from app.db import Database
from app.entries import service as entries
from app.targets import service as targets


def a_meal(db: Session) -> None:
    item = {"name": "a", "quantity": "1", "unit": "g"} | dict.fromkeys(entries.VALUES, "1")
    new = entries.NewMeal.model_validate({"id": str(uuid.uuid4()), "items": [item]})
    entries.create_meal(db, new, datetime.now(entries.ZONE))


def a_day_type(db: Session) -> None:
    targets.set_day_type(db, datetime.now(entries.ZONE).date(), "gym")


def targets_set(db: Session) -> None:
    amounts = dict.fromkeys(targets.VALUES, "100")
    save = targets.TargetSave.model_validate(
        {
            "inputs": {
                "weight_kg": "70",
                "height_cm": "170",
                "age_years": 30,
                "sex": "male",
                "daily_activity": "mostly_sitting",
                "training_days_per_week": 3,
                "session_minutes": 60,
                "intensity": "moderate",
                "fat_loss_rate_pct": "0",
            },
            "overrides": {"gym": amounts, "rest": amounts},
        }
    )
    targets.save_targets(db, save, datetime.now(entries.ZONE).date())


@pytest.mark.parametrize(
    ("revision", "write", "table"),
    [
        ("0005", a_meal, "meal"),
        ("0004", a_day_type, "day_setting"),
        ("0004", targets_set, "target_set"),
    ],
)
def test_a_downgrade_waits_for_a_save_in_progress_and_keeps_it(
    alembic_config: Config,
    database: Database,
    revision: str,
    write: Callable[[Session], None],
    table: str,
) -> None:
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with database.session() as db, db.begin():
                write(db)  # stored, but not committed yet
                downgrading = pool.submit(command.downgrade, alembic_config, revision)
                with pytest.raises(FutureTimeout):
                    downgrading.result(timeout=1)  # it waits for the save
            with pytest.raises(DBAPIError, match="would delete them"):
                downgrading.result(timeout=20)

        command.check(alembic_config)  # the refused downgrade changed nothing
        with database.session() as db:
            assert db.scalar(text(f"SELECT count(*) FROM {table}")) == 1  # noqa: S608
    finally:
        command.upgrade(alembic_config, "head")  # in case a table was dropped
