"""Saving targets and day types: AC-005 to AC-007. AC-008 (no session) is deferred."""

from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from alembic import command
from app.config import Settings
from app.db import Database
from app.main import create_app
from app.targets import service
from app.targets.models import DaySetting, TargetSet
from tests.helpers import ORIGIN
from tests.test_targets_calculation import A, C

TODAY = datetime.now(ZoneInfo("Asia/Kuala_Lumpur")).date()
YESTERDAY = TODAY - timedelta(days=1)
TOMORROW = TODAY + timedelta(days=1)
# Protein and fat exceed the calories, so nothing can be calculated.
NO_TARGET = A | {"weight_kg": "300", "age_years": 60, "fat_loss_rate_pct": "0.75"}
ALL_OVERRIDES = {"kcal": "2000", "protein_g": "150", "carbs_g": "200", "fat_g": "60"}


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


def save(client: TestClient, inputs: dict[str, Any] = A, **overrides: Any) -> Any:
    return client.put("/api/v1/targets", json={"inputs": inputs, "overrides": overrides})


def set_day(client: TestClient, day: date, day_type: str) -> Any:
    return client.put(f"/api/v1/days/{day}/day-type", json={"day_type": day_type})


def save_on(database: Database, day: date, inputs: dict[str, Any]) -> None:
    with database.session() as db, db.begin():
        service.save_targets(db, service.TargetSave(inputs=inputs), day)


def rows(database: Database, model: type[TargetSet] | type[DaySetting]) -> int:
    with database.session() as db:
        return db.scalar(select(func.count()).select_from(model)) or 0


def test_there_is_no_target_until_one_is_saved(client: TestClient) -> None:
    assert client.get("/api/v1/targets").json() == {"today": str(TODAY), "target": None}


def test_saving_stores_and_returns_the_calculated_targets(
    client: TestClient, database: Database
) -> None:
    saved = save(client)

    assert saved.status_code == 200
    body = saved.json()
    assert body["effective_from"] == str(TODAY)
    assert body["formula_version"] == "1"
    # Decimals travel as strings (docs/DATA-MODEL.md).
    assert body["effective"]["rest"] == {
        "kcal": "1910.00",
        "protein_g": "126.00",
        "carbs_g": "232.00",
        "fat_g": "53.00",
    }
    assert body["calculated"] == body["effective"]
    assert body["effective"]["gym"]["kcal"] == "2190.00"
    assert body["weekly_average_kcal"] == "2070"
    assert body["floor_applied"] is False
    assert body["inputs"]["sex"] == "male"
    assert client.get("/api/v1/targets").json()["target"] == body


def test_the_calorie_floor_is_reported(client: TestClient) -> None:
    assert save(client, C).json()["floor_applied"] is True


def test_an_override_applies_and_leaving_it_out_resets_it(
    client: TestClient, database: Database
) -> None:
    overridden = save(client, rest={"kcal": "1800", "protein_g": "0"}).json()

    assert overridden["effective"]["rest"]["kcal"] == "1800.00"
    assert overridden["effective"]["rest"]["protein_g"] == "0.00"  # zero is not "unset"
    assert overridden["effective"]["rest"]["carbs_g"] == "232.00"
    assert overridden["calculated"]["rest"]["kcal"] == "1910.00"
    assert overridden["effective"]["gym"]["kcal"] == "2190.00"
    assert overridden["weekly_average_kcal"] == "2023"

    reset = save(client).json()

    assert reset["effective"]["rest"]["kcal"] == "1910.00"
    assert reset["overrides"]["rest"]["kcal"] is None
    assert rows(database, TargetSet) == 1  # saving again today replaces today's row


def test_a_change_applies_from_today_and_earlier_days_keep_theirs(
    client: TestClient, database: Database
) -> None:
    save_on(database, YESTERDAY, A)

    assert save(client, rest={"kcal": "1700"}).status_code == 200

    assert client.get(f"/api/v1/days/{YESTERDAY}").json()["target"]["kcal"] == "1910.00"
    assert client.get(f"/api/v1/days/{TODAY}").json()["target"]["kcal"] == "1700.00"
    assert rows(database, TargetSet) == 2


def test_an_untouched_day_is_rest_and_the_toggle_persists(client: TestClient) -> None:
    save(client)
    day = f"/api/v1/days/{TODAY}"
    assert client.get(day).json()["day_type"] == "rest"

    toggled = set_day(client, TODAY, "gym").json()

    assert toggled == client.get(day).json()
    assert (toggled["day_type"], toggled["target"]["kcal"]) == ("gym", "2190.00")
    assert set_day(client, TODAY, "rest").json()["target"]["kcal"] == "1910.00"


def test_a_past_day_can_be_toggled_and_before_the_first_target_shows_none(
    client: TestClient,
) -> None:
    save(client)

    body = set_day(client, YESTERDAY, "gym").json()

    assert body == {"date": str(YESTERDAY), "day_type": "gym", "target": None}


def test_future_days_are_refused(client: TestClient, database: Database) -> None:
    for response in (client.get(f"/api/v1/days/{TOMORROW}"), set_day(client, TOMORROW, "gym")):
        assert (response.status_code, response.json()["code"]) == (422, "future_date")
    assert rows(database, DaySetting) == 0


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"inputs": A | {"weight_kg": "0"}}, "body.inputs.weight_kg"),
        ({"inputs": A | {"height_cm": "-1"}}, "body.inputs.height_cm"),
        ({"inputs": {k: v for k, v in A.items() if k != "sex"}}, "body.inputs.sex"),
        ({"inputs": A, "overrides": {"gym": {"kcal": "-1"}}}, "body.overrides.gym.kcal"),
        ({"inputs": A, "overrides": {"gym": {"fat_g": "NaN"}}}, "body.overrides.gym.fat_g"),
        ({"inputs": A, "overrides": {"rest": {"kcal": "2e3"}}}, "body.overrides.rest.kcal"),
        ({"inputs": A, "overrides": {"rest": {"kcal": 2000}}}, "body.overrides.rest.kcal"),
        ({"inputs": A, "overrides": {"rest": {"fat_g": "60.000"}}}, "body.overrides.rest.fat_g"),
        (
            {"inputs": A, "overrides": {"gym": {"kcal": "0E-999999999"}}},
            "body.overrides.gym.kcal",
        ),
        ({"inputs": A, "effective_from": "2020-01-01"}, "body.effective_from"),
    ],
)
def test_bad_values_name_the_field_and_change_nothing(
    client: TestClient, body: dict[str, Any], field: str
) -> None:
    before = save(client).json()

    response = client.put("/api/v1/targets", json=body)

    assert response.status_code == 422
    assert field in [error["field"] for error in response.json()["errors"]]
    assert client.get("/api/v1/targets").json()["target"] == before


@pytest.mark.parametrize("path", ["/api/v1/days/not-a-date", "/api/v1/days/2026-02-30"])
def test_a_bad_date_is_rejected(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 422


def test_a_bad_day_type_is_rejected(client: TestClient, database: Database) -> None:
    assert set_day(client, TODAY, "cardio").status_code == 422
    assert rows(database, DaySetting) == 0


def test_when_nothing_can_be_calculated_every_override_is_required(
    client: TestClient, database: Database
) -> None:
    partial = save(client, NO_TARGET, rest=ALL_OVERRIDES)

    assert (partial.status_code, partial.json()["code"]) == (422, "override_required")
    assert [error["field"] for error in partial.json()["errors"]] == [
        f"body.overrides.gym.{value}" for value in service.VALUES
    ]
    assert rows(database, TargetSet) == 0

    full = save(client, NO_TARGET, rest=ALL_OVERRIDES, gym=ALL_OVERRIDES)

    assert full.status_code == 200
    assert full.json()["calculated"] is None
    assert full.json()["effective"]["gym"]["kcal"] == "2000.00"


@pytest.mark.parametrize(
    "change",
    [
        "gym_kcal = NULL",  # only part of the calculated values missing
        "gym_kcal = -1",
        "rest_override_fat_g = 'NaN'",
        "weight_kg = 'NaN'",
        "other_inputs = '[]'",
    ],
)
def test_the_database_rejects_bad_target_rows(
    client: TestClient, database: Database, change: str
) -> None:
    save(client)
    with database.session() as db, pytest.raises(IntegrityError):
        db.execute(text(f"UPDATE target_set SET {change}"))  # noqa: S608


def test_downgrading_0005_never_deletes_saved_data(
    alembic_config: Config, client: TestClient, database: Database
) -> None:
    set_day(client, TODAY, "gym")

    with pytest.raises(DBAPIError, match="would delete them"):
        command.downgrade(alembic_config, "0004")

    command.check(alembic_config)  # the failed downgrade changed nothing
    assert rows(database, DaySetting) == 1
