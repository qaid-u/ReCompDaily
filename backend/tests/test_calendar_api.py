"""The History month view: which days have a meal, and which are gym days (FR-024)."""

from datetime import date, datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Database
from app.entries import service as entries
from app.main import create_app
from app.targets import service as targets
from tests.helpers import ORIGIN
from tests.test_entries_api import RICE, TODAY, save_at


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


def log(database: Database, day: str) -> entries.MealView:
    noon = datetime.combine(date.fromisoformat(day), time(12), entries.ZONE)
    return save_at(database, noon, RICE)


def set_type(database: Database, day: str, day_type: targets.DayType) -> None:
    with database.session() as db, db.begin():
        targets.set_day_type(db, date.fromisoformat(day), day_type)


def test_a_month_without_records_is_empty(client: TestClient) -> None:
    response = client.get("/api/v1/calendar/2024-02")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"month": "2024-02", "logged": [], "gym": []}


@pytest.mark.parametrize(
    ("month", "first", "last", "before", "after"),
    [
        ("2024-02", "2024-02-01", "2024-02-29", "2024-01-31", "2024-03-01"),
        ("2024-12", "2024-12-01", "2024-12-31", "2024-11-30", "2025-01-01"),
    ],
)
def test_only_the_days_of_the_month_are_listed(
    client: TestClient,
    database: Database,
    month: str,
    first: str,
    last: str,
    before: str,
    after: str,
) -> None:
    for day in (after, last, first, before, first):  # the first day has two meals
        log(database, day)
        set_type(database, day, "gym")

    body = client.get(f"/api/v1/calendar/{month}").json()

    assert body == {"month": month, "logged": [first, last], "gym": [first, last]}


def test_removed_meals_and_rest_days_are_not_marked(client: TestClient, database: Database) -> None:
    removed = log(database, "2024-05-02")
    log(database, "2024-05-03")
    kept_and_removed = log(database, "2024-05-03")
    for meal in (removed, kept_and_removed):
        assert client.delete(f"/api/v1/meals/{meal.id}").status_code == 204
    set_type(database, "2024-05-02", "gym")
    set_type(database, "2024-05-02", "rest")
    set_type(database, "2024-05-04", "gym")

    body = client.get("/api/v1/calendar/2024-05").json()

    assert body == {"month": "2024-05", "logged": ["2024-05-03"], "gym": ["2024-05-04"]}


def test_this_month_stops_at_today(client: TestClient, database: Database) -> None:
    # Nothing can be stored for a later day through the API; this puts it there anyway.
    tomorrow = TODAY + timedelta(days=1)
    for day in (TODAY, tomorrow):
        log(database, str(day))
        set_type(database, str(day), "gym")

    body = client.get(f"/api/v1/calendar/{TODAY:%Y-%m}").json()

    assert body["logged"] == body["gym"] == [str(TODAY)]


def test_a_future_month_is_refused(client: TestClient) -> None:
    next_month = (TODAY.replace(day=28) + timedelta(days=4)).strftime("%Y-%m")

    response = client.get(f"/api/v1/calendar/{next_month}")

    assert (response.status_code, response.json()["code"]) == (422, "future_date")
    assert response.json()["errors"][0]["field"] == "path.month"


@pytest.mark.parametrize(
    "month", ["2024-00", "2024-13", "0000-01", "2024-1", "2024-01-01", "january"]
)
def test_a_badly_formed_month_is_refused(client: TestClient, month: str) -> None:
    response = client.get(f"/api/v1/calendar/{month}")

    assert (response.status_code, response.json()["code"]) == (422, "validation_error")
