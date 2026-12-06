"""Saved foods: FR-015, FR-016, AC-024 to AC-026. AC-027 (no session) is deferred."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import Settings
from app.db import Database
from app.main import create_app
from app.saved_foods import service
from app.saved_foods.models import SavedFood, SavedFoodItem
from tests.helpers import ORIGIN
from tests.test_entries_api import EGG, RICE, day_meals, meal

URL = "/api/v1/saved-foods"


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


def food(name: str = "Nasi lemak", *items: dict[str, Any]) -> dict[str, Any]:
    return {"name": name, "items": list(items) or [RICE, EGG]}


@pytest.mark.parametrize(
    ("name", "key"),
    [("Nasi Lemak", "nasi lemak"), ("  nasi \t LEMAK\n", "nasi lemak"), ("Ä  B", "ä b")],
)
def test_the_match_rule_ignores_case_and_extra_spaces(name: str, key: str) -> None:
    assert service.name_key(name) == key


def test_a_saved_food_is_stored_with_code_made_totals(client: TestClient) -> None:
    response = client.post(URL, json=food("  Nasi   lemak "))

    saved = response.json()
    assert response.status_code == 201
    assert (saved["name"], saved["name_key"]) == ("Nasi   lemak", "nasi lemak")
    assert [item["name"] for item in saved["items"]] == ["Rice", "Egg"]
    assert saved["totals"] == {
        "kcal": "265.30",
        "protein_g": "10.30",
        "carbs_g": "42.30",
        "fat_g": "0.30",
    }
    assert client.get(URL).json() == [saved]


def test_saving_logs_nothing(client: TestClient, database: Database) -> None:
    client.post(URL, json=food())

    assert day_meals(client)["meals"] == []


def test_the_list_is_in_name_order(client: TestClient) -> None:
    for name in ("teh", "Roti", "Apam"):
        client.post(URL, json=food(name))

    assert [saved["name"] for saved in client.get(URL).json()] == ["Apam", "Roti", "teh"]


@pytest.mark.parametrize("again", ["nasi lemak", "NASI   LEMAK ", " Nasi  Lemak"])
def test_a_duplicate_name_is_refused_and_changes_nothing(
    client: TestClient, database: Database, again: str
) -> None:
    client.post(URL, json=food())

    response = client.post(URL, json=food(again, EGG))

    assert (response.status_code, response.json()["code"]) == (409, "saved_food_name_taken")
    with database.session() as db:
        assert db.scalar(select(func.count()).select_from(SavedFood)) == 1
        assert db.scalar(select(func.count()).select_from(SavedFoodItem)) == 2


@pytest.mark.parametrize(
    "body",
    [
        {"name": " ", "items": [RICE]},
        {"name": "x", "items": []},
        {"name": "x", "items": [RICE | {"quantity": "0"}]},
        {"name": "x", "items": [RICE | {"kcal": 195.1}]},
        {"name": "x", "items": [RICE | {"fat_g": "-1"}]},
        {"name": "x", "items": [RICE] * 21},
        {"name": "x", "items": [RICE], "id": "nope"},
    ],
)
def test_invalid_saved_foods_are_refused(
    client: TestClient, database: Database, body: dict[str, Any]
) -> None:
    assert client.post(URL, json=body).status_code == 422
    assert client.get(URL).json() == []


def test_a_meal_made_from_a_saved_food_is_a_separate_copy(client: TestClient) -> None:
    saved = client.post(URL, json=food()).json()
    copied = [{k: v for k, v in item.items() if k != "id"} for item in saved["items"]]
    logged = client.post("/api/v1/meals", json=meal(*copied)).json()

    # Editing the meal leaves the saved food alone.
    client.put(
        f"/api/v1/meals/{logged['id']}",
        json={"items": [logged["items"][0] | {"kcal": "1.00"}]},
    )
    assert client.get(URL).json() == [saved]
    # The saved food has no route that changes it; the meal is still as edited.
    assert day_meals(client)["meals"][0]["totals"]["kcal"] == "1.00"


def test_reading_saved_foods_changes_nothing(client: TestClient, database: Database) -> None:
    client.post(URL, json=food())
    with database.session() as db:
        before = db.execute(select(SavedFood.id, SavedFood.name_key, SavedFoodItem.id)).all()

    client.get(URL)
    client.get(URL)

    with database.session() as db:
        assert (
            db.execute(select(SavedFood.id, SavedFood.name_key, SavedFoodItem.id)).all() == before
        )
