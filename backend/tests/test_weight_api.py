"""Bodyweight: AC-031 and AC-032. AC-033 (no session) is deferred."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from alembic import command
from app.config import Settings
from app.db import Database
from app.main import create_app
from tests.helpers import ORIGIN
from tests.test_entries_api import TODAY


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


def save(client: TestClient, day: date | str, weight_kg: object = "70.4") -> Any:
    return client.put(f"/api/v1/weights/{day}", json={"weight_kg": weight_kg})


def stored(database: Database) -> list[tuple[str, str]]:
    with database.session() as db:
        rows = db.execute(text("SELECT local_date, weight_kg FROM weight_log ORDER BY local_date"))
        return [(str(day), str(weight_kg)) for day, weight_kg in rows]


def trends(client: TestClient) -> list[str]:
    return [reading["trend_kg"] for reading in client.get("/api/v1/weights").json()["readings"]]


def test_without_readings_the_list_is_empty(client: TestClient) -> None:
    response = client.get("/api/v1/weights")

    assert (response.status_code, response.json()) == (200, {"today": str(TODAY), "readings": []})
    assert response.headers["cache-control"] == "no-store"


def test_a_save_returns_the_whole_list_oldest_first(client: TestClient, settings: Settings) -> None:
    yesterday = TODAY - timedelta(days=1)
    save(client, TODAY, "70.4")

    response = save(client, yesterday, "70.2")

    assert response.status_code == 200
    assert response.json() == {
        "today": str(TODAY),
        "readings": [
            {"date": str(yesterday), "weight_kg": "70.20", "trend_kg": "70.20"},
            {"date": str(TODAY), "weight_kg": "70.40", "trend_kg": "70.30"},
        ],
    }
    other_device = TestClient(create_app(settings))
    assert other_device.get("/api/v1/weights").json() == response.json()


def test_the_trend_covers_the_date_and_the_6_before_it_and_ignores_gaps(
    client: TestClient,
) -> None:
    first = date(2026, 1, 1)
    # Offsets in days. Day 6 still includes day 0; day 7 no longer does.
    for offset, weight_kg in ((0, "80"), (6, "70"), (7, "72"), (20, "90")):
        save(client, first + timedelta(days=offset), weight_kg)

    assert trends(client) == ["80.00", "75.00", "71.00", "90.00"]


def test_the_trend_of_a_full_week_is_the_mean_of_seven(client: TestClient) -> None:
    for offset in range(9):
        save(client, date(2026, 1, 1) + timedelta(days=offset), str(70 + offset))

    assert trends(client)[-3:] == ["73.00", "74.00", "75.00"]


@pytest.mark.parametrize(
    ("weights", "trend"),
    [
        (["70.00", "70.01"], "70.01"),  # 70.005 rounds up
        (["70.02", "70.03"], "70.03"),  # 70.025: half to even would give 70.02
        (["70.00", "70.00", "70.01"], "70.00"),  # 70.00333...
        (["70.00", "70.01", "70.01"], "70.01"),  # 70.00666...
    ],
)
def test_the_trend_is_rounded_half_up(client: TestClient, weights: list[str], trend: str) -> None:
    for offset, weight_kg in enumerate(weights):
        save(client, date(2026, 1, 1) + timedelta(days=offset), weight_kg)

    assert trends(client)[-1] == trend


def test_the_earliest_possible_date_does_not_break_the_list(client: TestClient) -> None:
    assert save(client, date.min, "70").status_code == 200
    assert trends(client) == ["70.00"]


def test_saving_a_date_again_replaces_its_reading(client: TestClient, database: Database) -> None:
    save(client, TODAY, "70.4")

    response = save(client, TODAY, "69.95")

    assert response.json()["readings"] == [
        {"date": str(TODAY), "weight_kg": "69.95", "trend_kg": "69.95"}
    ]
    assert stored(database) == [(str(TODAY), "69.95")]


def test_saves_of_one_date_at_once_store_one_reading(
    client: TestClient, database: Database
) -> None:
    sent = [f"7{number}.00" for number in range(6)]

    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(pool.map(lambda value: save(client, TODAY, value).status_code, sent))

    assert codes == [200] * 6
    assert len(stored(database)) == 1
    assert stored(database)[0][1] in sent


@pytest.mark.parametrize(
    ("sent", "kept"),
    [("0.01", "0.01"), ("500", "500.00"), ("500.00", "500.00"), (" 70.5 ", "70.50")],
)
def test_the_bounds_are_allowed(
    client: TestClient, database: Database, sent: str, kept: str
) -> None:
    assert save(client, TODAY, sent).status_code == 200
    assert stored(database) == [(str(TODAY), kept)]


@pytest.mark.parametrize(
    "value",
    ["0", "0.00", "-70", "500.01", "501", "70.405", "70.400", "+70", "7e1", "NaN", "Infinity"]
    + ["", "70,4", "seventy", 70, 70.4, True, None],
)
def test_a_bad_weight_is_refused_and_changes_nothing(
    client: TestClient, database: Database, value: object
) -> None:
    save(client, TODAY, "70")

    response = save(client, TODAY, value)

    assert (response.status_code, response.json()["code"]) == (422, "validation_error")
    assert [error["field"] for error in response.json()["errors"]] == ["body.weight_kg"]
    assert stored(database) == [(str(TODAY), "70.00")]


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "body.weight_kg"),
        ({"weight_kg": "70", "date": "2020-01-01"}, "body.date"),
        ({"weight_kg": "70", "trend_kg": "70"}, "body.trend_kg"),
    ],
)
def test_a_bad_body_stores_nothing(
    client: TestClient, database: Database, body: dict[str, str], field: str
) -> None:
    response = client.put(f"/api/v1/weights/{TODAY}", json=body)

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [field]
    assert stored(database) == []


def test_a_future_date_is_refused(client: TestClient, database: Database) -> None:
    response = save(client, TODAY + timedelta(days=1))

    assert (response.status_code, response.json()["code"]) == (422, "future_date")
    assert stored(database) == []


def test_a_date_that_does_not_exist_is_refused(client: TestClient, database: Database) -> None:
    assert save(client, "2026-02-30").status_code == 422
    assert stored(database) == []


def test_there_is_no_way_to_delete_a_reading(client: TestClient, database: Database) -> None:
    save(client, TODAY)

    # No route takes DELETE; the framework answers 405 for a known path.
    assert client.delete(f"/api/v1/weights/{TODAY}").status_code == 405
    assert len(stored(database)) == 1


def test_a_write_from_another_site_stores_nothing(client: TestClient, database: Database) -> None:
    response = client.put(
        f"/api/v1/weights/{TODAY}",
        json={"weight_kg": "70"},
        headers={"Origin": "https://evil.example"},
    )

    assert response.status_code == 403
    assert stored(database) == []


@pytest.mark.parametrize("value", ["0", "-1", "500.01", "'NaN'", "NULL"])
def test_the_database_rejects_bad_weights(database: Database, value: str) -> None:
    statement = f"INSERT INTO weight_log VALUES ('2026-01-01', {value})"  # noqa: S608

    with database.session() as db, pytest.raises(IntegrityError):
        db.execute(text(statement))


def test_downgrading_0007_never_deletes_readings(
    alembic_config: Config, client: TestClient, database: Database
) -> None:
    save(client, TODAY, "70")

    with pytest.raises(DBAPIError, match="would delete them"):
        command.downgrade(alembic_config, "0006")

    command.check(alembic_config)  # the failed downgrade changed nothing
    assert stored(database) == [(str(TODAY), "70.00")]


def test_downgrading_0007_without_readings_or_ratings_keeps_the_meals(
    alembic_config: Config, database: Database
) -> None:
    with database.session() as db, db.begin():
        db.execute(
            text(
                "INSERT INTO meal (logged_at, local_date, created_at) "
                "VALUES ('2026-01-01 12:00+08', '2026-01-01', now())"
            )
        )
    try:
        command.downgrade(alembic_config, "0006")
        with database.session() as db:
            assert db.scalar(text("SELECT to_regclass('weight_log')")) is None
            assert db.scalar(text("SELECT count(*) FROM meal")) == 1
    finally:
        command.upgrade(alembic_config, "head")

    command.check(alembic_config)
    with database.session() as db:
        assert db.execute(text("SELECT rating FROM meal")).all() == [(None,)]
