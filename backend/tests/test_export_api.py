"""The export: AC-034, AC-035 and NFR-006. AC-036 (no session) is deferred."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings
from app.db import Base, Database
from app.export import service
from app.main import create_app
from app.targets import service as targets
from tests.helpers import ORIGIN
from tests.test_entries_api import EGG, RICE, TODAY, added, meal
from tests.test_targets_calculation import A

EXPORTED = {
    "meal": "id",
    "meal_item": "id",
    "target_set": "effective_from",
    "day_setting": "local_date",
    "weight_log": "local_date",
    "saved_food": "id",
    "saved_food_item": "id",
}
# Sign-in leftovers (secrets) and the AI cap counters and usage log (no meal text or photo).
NOT_EXPORTED = {"owner", "auth_session", "ai_daily_counter", "ai_usage_log"}


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


@pytest.fixture
def records(client: TestClient) -> None:
    """Targets, a day type, two weights saved newest first, and two meals.

    One item and one whole meal were removed. The removed meal was rated first.
    """
    overrides = {"rest": {"protein_g": "140.5"}}
    client.put("/api/v1/targets", json={"inputs": A, "overrides": overrides})
    client.put(f"/api/v1/days/{TODAY}/day-type", json={"day_type": "gym"})
    named = RICE | {"name": 'Nasi 饭 "=1+1"', "kcal": "999999.99"}
    edited = client.post("/api/v1/meals", json=meal(named, EGG)).json()
    client.put(f"/api/v1/meals/{edited['id']}", json={"items": [edited["items"][0], added(RICE)]})
    removed = client.post("/api/v1/meals", json=meal(EGG)).json()
    client.put(f"/api/v1/meals/{removed['id']}/rating", json={"rating": 4})
    for day, weight_kg in ((TODAY, "70.4"), (date(2026, 1, 1), "500")):
        client.put(f"/api/v1/weights/{day}", json={"weight_kg": weight_kg})
    client.delete(f"/api/v1/meals/{removed['id']}")
    client.post("/api/v1/saved-foods", json={"name": "Nasi lemak", "items": [RICE, EGG]})


def rows_by_table(document: Any) -> dict[str, list[dict[str, Any]]]:
    meals = [{k: v for k, v in entry.items() if k != "items"} for entry in document["meals"]]
    return {
        "meal": meals,
        "meal_item": [item for entry in document["meals"] for item in entry["items"]],
        "target_set": document["target_sets"],
        "day_setting": document["day_settings"],
        "weight_log": document["weights"],
        "saved_food": [
            {k: v for k, v in f.items() if k != "items"} for f in document["saved_foods"]
        ],
        "saved_food_item": [item for f in document["saved_foods"] for item in f["items"]],
    }


def assert_same(exported: Any, stored: Any, where: str) -> None:
    """Compares without the export's own conversion code."""
    if isinstance(stored, Decimal):
        assert isinstance(exported, str) and Decimal(exported) == stored, where
        assert exported == str(stored), where
    elif isinstance(stored, datetime):
        assert datetime.fromisoformat(exported) == stored, where
        assert exported.endswith("+08:00"), where
    elif isinstance(stored, date):
        assert exported == stored.isoformat(), where
    elif isinstance(stored, UUID):
        assert exported == str(stored), where
    else:
        assert (type(exported), exported) == (type(stored), stored), where


def test_every_table_is_exported_or_deliberately_left_out(database: Database) -> None:
    with database.session() as db:
        stored = set(
            db.scalars(
                text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = current_schema()"
                )
            )
        )
    stored.discard("alembic_version")

    assert stored == set(EXPORTED) | NOT_EXPORTED
    assert set(Base.metadata.tables) == stored


def test_every_stored_row_and_column_is_in_the_export(
    client: TestClient, database: Database, records: None
) -> None:
    document = client.get("/api/v1/export").json()

    exported = rows_by_table(document)
    with database.session() as db:
        for table, key in EXPORTED.items():
            query = f"SELECT * FROM {table}"  # noqa: S608  (fixed table names)
            stored = {str(row[key]): row for row in db.execute(text(query)).mappings()}
            found = {row[key]: row for row in exported[table]}
            assert len(exported[table]) == len(stored), table
            assert set(found) == set(stored), table
            for name, row in stored.items():
                assert set(found[name]) == set(row), table  # every column
                for column, value in row.items():
                    assert_same(found[name][column], value, f"{table}.{column}")
    assert document["counts"] == {
        "meals": 2,
        "meal_items": 4,
        "target_sets": 1,
        "day_settings": 1,
        "weights": 2,
        "saved_foods": 1,
        "saved_food_items": 2,
    }


def test_removed_records_and_overrides_are_included(client: TestClient, records: None) -> None:
    document = client.get("/api/v1/export").json()

    items = rows_by_table(document)["meal_item"]
    assert [meal_["deleted_at"] is not None for meal_ in document["meals"]] == [False, True]
    assert [item["name"] for item in items if item["deleted_at"]] == ["Egg"]
    assert document["target_sets"][0]["rest_override_protein_g"] == "140.50"
    assert 'Nasi 饭 "=1+1"' in [item["name"] for item in items]
    # An unrated meal says so; a removed meal keeps its rating.
    assert [meal_["rating"] for meal_ in document["meals"]] == [None, 4]
    saved = document["saved_foods"][0]
    assert (saved["name"], saved["name_key"]) == ("Nasi lemak", "nasi lemak")
    assert [item["name"] for item in saved["items"]] == ["Rice", "Egg"]
    assert document["weights"] == [
        {"local_date": "2026-01-01", "weight_kg": "500.00"},
        {"local_date": str(TODAY), "weight_kg": "70.40"},
    ]


def test_the_file_describes_itself_and_is_a_download(client: TestClient) -> None:
    response = client.get("/api/v1/export")

    document = response.json()
    exported_at = datetime.fromisoformat(document["exported_at"])
    assert (document["format"], document["version"]) == ("recomp-export", 3)
    assert document["time_zone"] == "Asia/Kuala_Lumpur"
    lists = ("meals", "target_sets", "day_settings", "weights", "saved_foods")
    assert document["counts"] == dict.fromkeys((*lists, "meal_items", "saved_food_items"), 0)
    assert [document[name] for name in lists] == [[], [], [], [], []]
    assert response.headers["content-type"] == "application/json"
    assert response.headers["content-disposition"] == (
        f'attachment; filename="recomp-export-{exported_at.date()}.json"'
    )
    assert response.headers["cache-control"] == "no-store"
    assert int(response.headers["content-length"]) == len(response.content)


def test_a_save_made_during_the_export_is_in_none_of_it(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, records: None
) -> None:
    read_targets = targets.all_records

    def save_then_read(db: Any) -> Any:
        # The meals have been read. Another request now stores something in each part.
        client.post("/api/v1/meals", json=meal(RICE))
        client.put(f"/api/v1/days/{date(2026, 1, 1)}/day-type", json={"day_type": "gym"})
        client.put(f"/api/v1/weights/{date(2026, 1, 2)}", json={"weight_kg": "70"})
        return read_targets(db)

    monkeypatch.setattr(targets, "all_records", save_then_read)
    during = client.get("/api/v1/export").json()
    monkeypatch.undo()

    parts = ("meals", "day_settings", "weights")
    assert [during["counts"][part] for part in parts] == [2, 1, 2]
    after = client.get("/api/v1/export").json()["counts"]
    assert [after[part] for part in parts] == [3, 2, 3]


def test_the_export_cannot_write(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, records: None
) -> None:
    refused: list[str] = []

    def try_to_write(db: Any, now: datetime) -> Any:
        try:
            db.execute(text("UPDATE meal SET deleted_at = NULL"))
        except Exception as error:
            refused.append(str(error))
        return {}

    monkeypatch.setattr(service, "build", try_to_write)
    client.get("/api/v1/export")

    assert len(refused) == 1 and "read-only transaction" in refused[0]


def test_a_failure_partway_sends_an_error_and_no_file(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, records: None
) -> None:
    def fail(db: Any) -> Any:
        raise RuntimeError("canary-detail")

    monkeypatch.setattr(targets, "all_records", fail)  # after the meals were read
    client = TestClient(create_app(settings), raise_server_exceptions=False)

    response = client.get("/api/v1/export")

    assert (response.status_code, response.json()["code"]) == (500, "internal_error")
    assert "content-disposition" not in response.headers
    assert "canary" not in response.text and "Nasi" not in response.text
