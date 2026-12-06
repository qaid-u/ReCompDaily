"""Manual entries: AC-009 to AC-012, NFR-006 and NFR-007. AC-013 (no session) is deferred."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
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
from tests.helpers import ORIGIN, make_settings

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


@pytest.mark.parametrize("field", ["quantity", "kcal", "fat_g"])
@pytest.mark.parametrize(
    "value",
    [
        # Forms the browser cannot read, so it would not scale the values with them.
        "300.000",
        "+300",
        "3e2",
        "3_00",
        "١٥",  # Arabic-Indic digits
        "１５",  # full-width digits
        "1,5",
        "-0",
        "300\x1c",  # Python's strip() would drop this; the browser's trim() does not
        "",
        ".",
        "0E-999999999",
        "0E+999999999",
        # Numbers that are not sent as text go through binary floating point.
        150,
        1.5,
        1.0000000000000001,
        999999.9900000000001,
        True,
    ],
)
def test_a_number_that_is_not_plain_text_is_refused(
    client: TestClient, database: Database, field: str, value: object
) -> None:
    response = client.post("/api/v1/meals", json=meal(RICE | {field: value}))

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [f"body.items.0.{field}"]
    assert "plain number" in response.json()["errors"][0]["message"]
    assert counts(database) == (0, 0)


@pytest.mark.parametrize(
    ("sent", "stored"),
    [("150", "150.00"), ("5.", "5.00"), (".5", "0.50"), (" 007.10 ", "7.10")],
)
def test_plain_text_numbers_are_stored_exactly(client: TestClient, sent: str, stored: str) -> None:
    item = RICE | {"quantity": sent, "kcal": sent}

    saved = client.post("/api/v1/meals", json=meal(item)).json()["items"][0]

    assert (saved["quantity"], saved["kcal"]) == (stored, stored)


def test_an_edit_follows_the_same_number_rule(client: TestClient, database: Database) -> None:
    entry = client.post("/api/v1/meals", json=meal(RICE)).json()
    rows = stored_items(database)
    item = entry["items"][0] | {"quantity": "300.000"}

    response = client.put(url(entry), json={"items": [item]})

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == ["body.items.0.quantity"]
    assert stored_items(database) == rows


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


def test_a_meal_added_to_a_past_day_is_stored_at_noon_that_day(
    client: TestClient, database: Database
) -> None:
    past = TODAY - timedelta(days=3)

    response = client.post("/api/v1/meals", json=meal() | {"day": str(past)})

    assert response.status_code == 201
    assert response.json()["local_date"] == str(past)
    assert response.json()["logged_at"].startswith(f"{past}T12:00:00")
    assert len(day_meals(client, past)["meals"]) == 1
    assert day_meals(client)["meals"] == []  # AC-028: only that date changes
    with database.session() as db:
        stored = db.scalars(select(Meal)).one()
        assert stored.logged_at == datetime(past.year, past.month, past.day, 4, tzinfo=UTC)


def test_adding_with_todays_date_uses_the_server_time(client: TestClient) -> None:
    body = client.post("/api/v1/meals", json=meal() | {"day": str(TODAY)}).json()

    assert body["local_date"] == str(TODAY)
    assert not body["logged_at"].startswith(f"{TODAY}T12:00:00")  # unless run at noon


def test_a_past_day_meal_can_be_saved_twice_edited_rated_and_removed(client: TestClient) -> None:
    past = str(TODAY - timedelta(days=2))
    body = meal() | {"day": past}
    first = client.post("/api/v1/meals", json=body)
    again = client.post("/api/v1/meals", json=body)
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json() == first.json()

    entry = first.json()
    link = url(entry)
    edit = {"items": [{**EGG, "id": str(uuid.uuid4())}]}
    assert client.put(link, json=edit).json()["local_date"] == past
    assert client.put(f"{link}/rating", json={"rating": 4}).json()["rating"] == 4
    assert client.delete(link).status_code == 204
    assert day_meals(client, date.fromisoformat(past))["meals"] == []


def test_a_future_day_is_refused_and_nothing_is_created(
    client: TestClient, database: Database
) -> None:
    body = meal() | {"day": str(TODAY + timedelta(days=1))}

    response = client.post("/api/v1/meals", json=body)

    assert (response.status_code, response.json()["code"]) == (422, "future_date")
    assert response.json()["errors"][0]["field"] == "body.day"
    assert counts(database) == (0, 0)


def test_a_future_day_is_refused_before_the_database_is_used() -> None:
    # No database is configured: the refusal must not need one (AC-029).
    unconnected = TestClient(create_app(make_settings()), headers={"Origin": ORIGIN})

    response = unconnected.post(
        "/api/v1/meals", json=meal() | {"day": str(TODAY + timedelta(days=1))}
    )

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


def stored_items(database: Database) -> list[tuple[Any, ...]]:
    """Every item row, removed ones too."""
    with database.session() as db:
        rows = db.scalars(select(MealItem).order_by(MealItem.id)).all()
        return [
            (str(row.id), row.name, str(row.quantity), str(row.kcal), row.position, row.deleted_at)
            for row in rows
        ]


def added(item: dict[str, Any]) -> dict[str, Any]:
    return item | {"id": str(uuid.uuid4())}


@pytest.fixture
def saved(client: TestClient) -> Any:
    """A stored entry of rice and an egg, as the API returns it."""
    return client.post("/api/v1/meals", json=meal(RICE, EGG)).json()


def url(entry: Any) -> str:
    return f"/api/v1/meals/{entry['id']}"


def test_one_entry_can_be_read(client: TestClient, saved: Any) -> None:
    response = client.get(url(saved))

    assert (response.status_code, response.json()) == (200, saved)
    assert len({item["id"] for item in saved["items"]}) == 2


def test_an_edit_changes_adds_and_removes_items_and_recalculates(
    client: TestClient, database: Database
) -> None:
    earlier = datetime.now(UTC) - timedelta(days=3)
    entry = save_at(database, earlier, RICE, EGG).model_dump(mode="json")
    rice, egg = entry["items"]
    water = added(RICE | {"name": "Water"} | dict.fromkeys(service.VALUES, "0"))

    response = client.put(
        url(entry), json={"items": [egg | {"quantity": "2", "kcal": "140.40"}, water]}
    )

    assert response.status_code == 200
    body = response.json()
    assert [(item["id"], item["name"]) for item in body["items"]] == [
        (egg["id"], "Egg"),
        (water["id"], "Water"),
    ]
    assert (body["totals"]["kcal"], body["totals"]["protein_g"]) == ("140.40", "6.20")
    # The entry stays on its day, at its time.
    assert body["local_date"] == entry["local_date"]
    assert datetime.fromisoformat(body["logged_at"]) == datetime.fromisoformat(entry["logged_at"])
    day = day_meals(client, date.fromisoformat(entry["local_date"]))
    assert (day["meals"], day["totals"]) == ([body], body["totals"])
    # The removed item is hidden, and kept with its values.
    rows = {row[0]: row for row in stored_items(database)}
    assert rows[rice["id"]][1:4] == ("Rice", "150.00", "195.10")
    assert rows[rice["id"]][5] is not None
    assert counts(database) == (1, 3)


def test_the_same_edit_sent_again_changes_nothing(
    client: TestClient, database: Database, saved: Any
) -> None:
    body = {"items": [saved["items"][1], added(RICE)]}
    first = client.put(url(saved), json=body)
    rows = stored_items(database)

    again = client.put(url(saved), json=body)

    assert (again.status_code, again.json()) == (200, first.json())
    assert stored_items(database) == rows  # also the time the item was removed


def test_the_last_edit_wins_and_can_bring_an_item_back(
    client: TestClient, database: Database, saved: Any
) -> None:
    client.put(url(saved), json={"items": [saved["items"][1]]})

    response = client.put(url(saved), json={"items": saved["items"]})

    assert response.json() == saved
    assert counts(database) == (1, 2)


def test_a_create_sent_again_after_an_edit_is_refused(
    client: TestClient, database: Database
) -> None:
    body = meal(RICE, EGG)
    entry = client.post("/api/v1/meals", json=body).json()
    client.put(url(entry), json={"items": [entry["items"][0]]})

    response = client.post("/api/v1/meals", json=body)

    assert response.status_code == 409
    assert counts(database) == (1, 2)


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"name": "  "}, "name"),
        ({"unit": ""}, "unit"),
        ({"quantity": "0"}, "quantity"),
        ({"quantity": "-2"}, "quantity"),
        ({"kcal": "-0.01"}, "kcal"),
        ({"fat_g": "NaN"}, "fat_g"),
        ({"source": "ai"}, "source"),
        ({"id": "not-an-id"}, "id"),
    ],
)
def test_a_bad_edit_names_its_field_and_changes_nothing(
    client: TestClient, database: Database, saved: Any, change: dict[str, Any], field: str
) -> None:
    rows = stored_items(database)
    rice, egg = saved["items"]

    response = client.put(url(saved), json={"items": [rice | {"name": "Changed"}, egg | change]})

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [f"body.items.1.{field}"]
    assert stored_items(database) == rows


@pytest.mark.parametrize(
    ("make", "field"),
    [
        (lambda rice: {"items": []}, "body.items"),  # the last item cannot be removed
        (lambda rice: {"items": [added(RICE) for _ in range(21)]}, "body.items"),
        (lambda rice: {"items": [rice, rice]}, "body.items"),
        (lambda rice: {"items": [RICE]}, "body.items.0.id"),
        (lambda rice: {"items": [rice], "totals": {}}, "body.totals"),
        (lambda rice: {"items": [rice], "logged_at": "2020-01-01"}, "body.logged_at"),
    ],
)
def test_a_bad_item_list_changes_nothing(
    client: TestClient, database: Database, saved: Any, make: Any, field: str
) -> None:
    rows = stored_items(database)

    response = client.put(url(saved), json=make(saved["items"][0]))

    assert response.status_code == 422
    assert field in [error["field"] for error in response.json()["errors"]]
    assert stored_items(database) == rows


def test_an_item_of_another_entry_cannot_be_taken(
    client: TestClient, database: Database, saved: Any
) -> None:
    other = client.post("/api/v1/meals", json=meal(RICE)).json()
    rows = stored_items(database)

    response = client.put(url(other), json={"items": [other["items"][0], saved["items"][0]]})

    assert (response.status_code, response.json()["code"]) == (422, "item_id_taken")
    assert stored_items(database) == rows


def test_a_removed_entry_leaves_views_and_totals_but_stays_stored(
    client: TestClient, database: Database, saved: Any
) -> None:
    other = client.post("/api/v1/meals", json=meal(EGG)).json()
    rows = stored_items(database)

    response = client.delete(url(saved))

    assert (response.status_code, response.content) == (204, b"")
    assert response.headers["cache-control"] == "no-store"
    day = day_meals(client)
    assert (day["meals"], day["totals"]) == ([other], other["totals"])
    assert stored_items(database) == rows  # nothing deleted or changed
    assert counts(database) == (2, 3)

    for later in (client.get(url(saved)), client.put(url(saved), json={"items": [added(RICE)]})):
        assert (later.status_code, later.json()["code"]) == (404, "meal_not_found")
    assert stored_items(database) == rows


def test_removing_again_keeps_the_first_removal(
    client: TestClient, database: Database, saved: Any
) -> None:
    def removed_at() -> datetime | None:
        with database.session() as db:
            return db.scalars(select(Meal.deleted_at)).one()

    client.delete(url(saved))
    first = removed_at()

    assert client.delete(url(saved)).status_code == 204
    assert first is not None
    assert removed_at() == first


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_an_unknown_entry_is_not_found(client: TestClient, database: Database, method: str) -> None:
    body = {"items": [added(RICE)]} if method == "PUT" else None

    unknown = client.request(method, f"/api/v1/meals/{uuid.uuid4()}", json=body)
    malformed = client.request(method, "/api/v1/meals/not-an-id", json=body)

    assert (unknown.status_code, unknown.json()["code"]) == (404, "meal_not_found")
    assert malformed.status_code == 422
    assert counts(database) == (0, 0)


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_another_site_cannot_change_an_entry(
    client: TestClient, database: Database, saved: Any, method: str
) -> None:
    rows = stored_items(database)

    response = client.request(
        method,
        url(saved),
        json={"items": [added(RICE)]},
        headers={"Origin": "https://evil.example"},
    )

    assert response.status_code == 403
    assert stored_items(database) == rows
    assert day_meals(client)["meals"] == [saved]


def test_an_edit_waits_for_a_removal_and_then_finds_nothing(
    client: TestClient, database: Database, saved: Any
) -> None:
    rows = stored_items(database)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with database.session() as db, db.begin():
            service.remove_meal(db, uuid.UUID(saved["id"]), datetime.now(UTC))
            db.flush()
            editing = pool.submit(client.put, url(saved), json={"items": [added(RICE)]})
            with pytest.raises(FutureTimeout):
                editing.result(timeout=0.5)  # it waits for the removal to finish
        response = editing.result(timeout=10)

    assert response.status_code == 404
    assert stored_items(database) == rows


def test_edits_made_at_once_take_turns(client: TestClient, database: Database, saved: Any) -> None:
    bodies = [{"items": [added(RICE), added(EGG)]} for _ in range(6)]

    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(pool.map(lambda body: client.put(url(saved), json=body).status_code, bodies))

    assert codes == [200] * 6
    shown = [item["id"] for item in client.get(url(saved)).json()["items"]]
    assert shown in [[item["id"] for item in body["items"]] for body in bodies]
    assert counts(database) == (1, 14)
