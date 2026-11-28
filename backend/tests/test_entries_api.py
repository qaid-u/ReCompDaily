"""Manual entries: AC-009, AC-012 and NFR-007. AC-013 (no session) is deferred."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from alembic import command
from app.config import Settings
from app.db import Database
from app.entries import service
from app.entries.models import Meal, MealItem
from app.main import create_app
from tests.helpers import ORIGIN

TODAY = datetime.now(service.ZONE).date()
RICE: dict[str, Any] = {
    "name": "Rice",
    "quantity": "150",
    "unit": "g",
    "kcal": "195.10",
    "protein_g": "4.10",
    "carbs_g": "42.20",
    "fat_g": "0.10",
}
EGG: dict[str, Any] = {
    "name": "Egg",
    "quantity": "1",
    "unit": "large",
    "kcal": "70.20",
    "protein_g": "6.20",
    "carbs_g": "0.10",
    "fat_g": "0.20",
}


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


def meal(*items: dict[str, Any], id: str | None = None) -> dict[str, Any]:
    return {"id": id or str(uuid.uuid4()), "items": list(items) or [RICE]}


def day_meals(client: TestClient, day: date = TODAY) -> Any:
    return client.get(f"/api/v1/days/{day}/meals").json()


def counts(database: Database) -> tuple[int, int]:
    with database.session() as db:
        return (
            db.scalar(select(func.count()).select_from(Meal)) or 0,
            db.scalar(select(func.count()).select_from(MealItem)) or 0,
        )


def save_at(database: Database, when: datetime, *items: dict[str, Any]) -> service.MealView:
    new = service.NewMeal.model_validate(meal(*items))
    with database.session() as db, db.begin():
        return service.create_meal(db, new, when)[0]


def test_a_day_without_entries_is_empty(client: TestClient) -> None:
    zero = {"kcal": "0.00", "protein_g": "0.00", "carbs_g": "0.00", "fat_g": "0.00"}
    assert day_meals(client) == {"date": str(TODAY), "meals": [], "totals": zero}


def test_a_saved_entry_has_totals_summed_from_its_items(client: TestClient) -> None:
    response = client.post("/api/v1/meals", json=meal(RICE, EGG))

    assert response.status_code == 201
    body = response.json()
    # Exact decimals: 0.1 + 0.2 is 0.30 here.
    assert body["totals"] == {
        "kcal": "265.30",
        "protein_g": "10.30",
        "carbs_g": "42.30",
        "fat_g": "0.30",
    }
    assert body["local_date"] == str(TODAY)
    assert body["logged_at"].endswith("+08:00")
    assert [item["name"] for item in body["items"]] == ["Rice", "Egg"]
    assert body["items"][0]["quantity"] == "150.00"


def test_another_device_reads_the_entry_and_the_day_total(
    client: TestClient, settings: Settings
) -> None:
    first = client.post("/api/v1/meals", json=meal(RICE)).json()
    second = client.post("/api/v1/meals", json=meal(EGG)).json()

    other_device = TestClient(create_app(settings))
    body = day_meals(other_device)

    assert body["meals"] == [first, second]  # in the order saved
    assert body["totals"]["kcal"] == "265.30"


def test_text_is_trimmed_and_zero_values_are_allowed(client: TestClient) -> None:
    water = (
        RICE | {"name": "  Air kosong 水 ", "unit": " cawan "} | dict.fromkeys(service.VALUES, "0")
    )

    item = client.post("/api/v1/meals", json=meal(water)).json()["items"][0]

    assert (item["name"], item["unit"], item["kcal"]) == ("Air kosong 水", "cawan", "0.00")


def test_the_upper_bounds_and_the_item_limit_are_allowed(client: TestClient) -> None:
    largest = {
        "name": "n" * 100,
        "unit": "u" * 20,
        "quantity": "999999.99",
    } | dict.fromkeys(service.VALUES, "999999.99")

    response = client.post("/api/v1/meals", json=meal(*[largest] * service.MAX_ITEMS))

    assert response.status_code == 201
    assert response.json()["totals"]["kcal"] == "19999999.80"


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"name": ""}, "name"),
        ({"name": "   "}, "name"),
        ({"name": "n" * 101}, "name"),
        ({"name": "a\u0000b"}, "name"),
        ({"name": "a\nb"}, "name"),
        ({"unit": " "}, "unit"),
        ({"unit": "u" * 21}, "unit"),
        ({"quantity": "0"}, "quantity"),
        ({"quantity": "-1"}, "quantity"),
        ({"quantity": "1.005"}, "quantity"),
        ({"quantity": "1000000"}, "quantity"),
        ({"kcal": "-0.01"}, "kcal"),
        ({"protein_g": "NaN"}, "protein_g"),
        ({"carbs_g": "Infinity"}, "carbs_g"),
        ({"fat_g": "1e30"}, "fat_g"),
        ({"fat_g": "abc"}, "fat_g"),
        ({"kcal": None}, "kcal"),
        ({"source": "ai"}, "source"),
    ],
)
def test_a_bad_item_names_its_field_and_stores_nothing(
    client: TestClient, database: Database, change: dict[str, Any], field: str
) -> None:
    response = client.post("/api/v1/meals", json=meal(RICE, EGG | change))

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [f"body.items.1.{field}"]
    assert counts(database) == (0, 0)


def test_a_missing_value_is_rejected(client: TestClient, database: Database) -> None:
    item = {key: value for key, value in RICE.items() if key != "fat_g"}

    response = client.post("/api/v1/meals", json=meal(item))

    assert response.json()["errors"][0]["field"] == "body.items.0.fat_g"
    assert counts(database) == (0, 0)


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"id": str(uuid.uuid4()), "items": []}, "body.items"),
        (meal(*[RICE] * (service.MAX_ITEMS + 1)), "body.items"),
        ({"items": [RICE]}, "body.id"),
        ({"id": "not-an-id", "items": [RICE]}, "body.id"),
        # Totals and times are worked out by the server, never accepted.
        (meal() | {"totals": {"kcal": "1"}}, "body.totals"),
        (meal() | {"logged_at": "2020-01-01T00:00:00Z"}, "body.logged_at"),
    ],
)
def test_a_bad_entry_stores_nothing(
    client: TestClient, database: Database, body: dict[str, Any], field: str
) -> None:
    response = client.post("/api/v1/meals", json=body)

    assert response.status_code == 422
    assert field in [error["field"] for error in response.json()["errors"]]
    assert counts(database) == (0, 0)


def test_text_that_is_not_valid_unicode_is_rejected(client: TestClient, database: Database) -> None:
    body = (
        f'{{"id": "{uuid.uuid4()}", "items": [{{"name": "\\ud800", "quantity": "1",'
        ' "unit": "g", "kcal": "1", "protein_g": "1", "carbs_g": "1", "fat_g": "1"}]}'
    )

    response = client.post(
        "/api/v1/meals", content=body, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert counts(database) == (0, 0)


def test_the_same_save_sent_again_stores_one_entry(client: TestClient, database: Database) -> None:
    body = meal(RICE, EGG)
    first = client.post("/api/v1/meals", json=body)
    # The same content written differently.
    again = client.post(
        "/api/v1/meals",
        json=body | {"items": [RICE | {"quantity": "150.00", "name": "Rice "}, EGG]},
    )

    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json() == first.json()
    assert counts(database) == (1, 2)


@pytest.mark.parametrize("items", [[RICE], [EGG, RICE], [RICE, EGG | {"kcal": "70.21"}]])
def test_an_id_reused_for_other_content_is_refused(
    client: TestClient, database: Database, items: list[dict[str, Any]]
) -> None:
    body = meal(RICE, EGG)
    saved = client.post("/api/v1/meals", json=body).json()

    response = client.post("/api/v1/meals", json=body | {"items": items})

    assert (response.status_code, response.json()["code"]) == (409, "meal_id_reused")
    assert day_meals(client)["meals"] == [saved]
    assert counts(database) == (1, 2)


def test_two_saves_of_one_id_at_once_store_one_entry(
    client: TestClient, database: Database
) -> None:
    body = meal(RICE, EGG)

    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(
            pool.map(lambda _: client.post("/api/v1/meals", json=body).status_code, range(6))
        )

    assert sorted(codes) == [200] * 5 + [201]
    assert counts(database) == (1, 2)


def test_a_removed_entry_is_hidden_and_its_id_cannot_be_saved_again(
    client: TestClient, database: Database
) -> None:
    body = meal()
    client.post("/api/v1/meals", json=body)
    with database.session() as db, db.begin():
        db.execute(text("UPDATE meal SET deleted_at = now()"))

    assert day_meals(client)["meals"] == []
    assert client.post("/api/v1/meals", json=body).status_code == 409


@pytest.mark.parametrize(
    ("utc", "local"),
    [
        (datetime(2026, 1, 14, 15, 59, 59, tzinfo=UTC), date(2026, 1, 14)),
        (datetime(2026, 1, 14, 16, 0, tzinfo=UTC), date(2026, 1, 15)),
    ],
)
def test_the_day_changes_at_midnight_in_malaysia(
    client: TestClient, database: Database, utc: datetime, local: date
) -> None:
    saved = save_at(database, utc, RICE)

    assert saved.local_date == local
    assert len(day_meals(client, local)["meals"]) == 1


def test_future_days_are_refused(client: TestClient) -> None:
    response = client.get(f"/api/v1/days/{TODAY + timedelta(days=1)}/meals")

    assert (response.status_code, response.json()["code"]) == (422, "future_date")


def test_a_write_from_another_site_stores_nothing(client: TestClient, database: Database) -> None:
    response = client.post("/api/v1/meals", json=meal(), headers={"Origin": "https://evil.example"})

    assert response.status_code == 403
    assert counts(database) == (0, 0)


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE meal SET local_date = local_date + 1",
        "UPDATE meal_item SET quantity = 0",
        "UPDATE meal_item SET quantity = 'NaN'",
        "UPDATE meal_item SET kcal = -1",
        "UPDATE meal_item SET fat_g = 'NaN'",
        "UPDATE meal_item SET name = '  '",
        "UPDATE meal_item SET unit = ''",
        "UPDATE meal_item SET position = -1",
        "UPDATE meal_item SET source = 'guess'",
        "DELETE FROM meal",  # its items stop it
    ],
)
def test_the_database_rejects_bad_rows(
    client: TestClient, database: Database, statement: str
) -> None:
    client.post("/api/v1/meals", json=meal())

    with database.session() as db, pytest.raises(IntegrityError):
        db.execute(text(statement))


def test_the_new_tables_have_row_level_security(database: Database) -> None:
    with database.session() as db:
        found = db.scalars(
            text(
                "SELECT relname FROM pg_class WHERE relrowsecurity "
                "AND relname IN ('meal', 'meal_item') ORDER BY relname"
            )
        ).all()
    assert found == ["meal", "meal_item"]


def test_downgrading_0006_never_deletes_entries(
    alembic_config: Config, client: TestClient, database: Database
) -> None:
    client.post("/api/v1/meals", json=meal())

    with pytest.raises(DBAPIError, match="would delete them"):
        command.downgrade(alembic_config, "0005")

    command.check(alembic_config)  # the failed downgrade changed nothing
    assert counts(database) == (1, 1)
