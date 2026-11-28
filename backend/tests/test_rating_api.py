"""A meal's rating: 1 to 5, or none."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from datetime import UTC, datetime
from typing import Any

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from alembic import command
from app.config import Settings
from app.db import Database
from app.entries import service
from app.main import create_app
from tests.helpers import ORIGIN
from tests.test_entries_api import EGG, RICE, TODAY, added, day_meals, meal, url


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


@pytest.fixture
def body() -> dict[str, Any]:
    return meal(RICE, EGG)


@pytest.fixture
def saved(client: TestClient, body: dict[str, Any]) -> Any:
    return client.post("/api/v1/meals", json=body).json()


def rate(client: TestClient, entry: Any, rating: object) -> Any:
    return client.put(f"{url(entry)}/rating", json={"rating": rating})


def ratings(database: Database) -> list[int | None]:
    with database.session() as db:
        return list(db.scalars(text("SELECT rating FROM meal")))


def test_a_new_entry_is_not_rated(client: TestClient, saved: Any) -> None:
    assert saved["rating"] is None
    assert client.get(url(saved)).json()["rating"] is None
    assert day_meals(client)["meals"][0]["rating"] is None


@pytest.mark.parametrize("rating", [1, 2, 3, 4, 5])
def test_a_rating_is_saved_and_changes_nothing_else(
    client: TestClient, saved: Any, rating: int
) -> None:
    response = rate(client, saved, rating)

    assert (response.status_code, response.json()) == (200, saved | {"rating": rating})
    assert client.get(url(saved)).json() == response.json()
    assert day_meals(client)["meals"] == [response.json()]


def test_a_rating_can_be_replaced_and_cleared(
    client: TestClient, database: Database, saved: Any
) -> None:
    rate(client, saved, 2)
    assert rate(client, saved, 5).json()["rating"] == 5

    response = rate(client, saved, None)

    assert (response.status_code, response.json()) == (200, saved)
    assert ratings(database) == [None]


@pytest.mark.parametrize(
    ("sent", "field"),
    [
        *(
            ({"rating": value}, "body.rating")
            for value in (0, 6, -1, "3", 3.0, 3.5, True, False, [3], "")
        ),
        ({}, "body.rating"),  # null must be sent to clear it
        ({"rating": 3, "note": "x"}, "body.note"),
    ],
)
def test_a_bad_rating_is_refused_and_changes_nothing(
    client: TestClient, database: Database, saved: Any, sent: dict[str, Any], field: str
) -> None:
    rate(client, saved, 4)

    response = client.put(f"{url(saved)}/rating", json=sent)

    assert (response.status_code, response.json()["code"]) == (422, "validation_error")
    assert [error["field"] for error in response.json()["errors"]] == [field]
    assert ratings(database) == [4]


@pytest.mark.parametrize("rating", [3, None])
def test_a_missing_or_removed_entry_cannot_be_rated(
    client: TestClient, database: Database, saved: Any, rating: int | None
) -> None:
    rate(client, saved, 2)
    client.delete(url(saved))

    for entry in (saved, {"id": str(uuid.uuid4())}):
        response = rate(client, entry, rating)
        assert (response.status_code, response.json()["code"]) == (404, "meal_not_found")
    assert ratings(database) == [2]


def test_editing_an_entry_keeps_its_rating(client: TestClient, saved: Any) -> None:
    rate(client, saved, 4)

    response = client.put(url(saved), json={"items": [saved["items"][1], added(RICE)]})

    assert response.json()["rating"] == 4
    assert client.get(url(saved)).json()["rating"] == 4


def test_an_edit_cannot_set_the_rating(client: TestClient, database: Database, saved: Any) -> None:
    response = client.put(url(saved), json={"items": saved["items"], "rating": 5})

    assert response.status_code == 422
    assert ratings(database) == [None]


def test_a_create_sent_again_after_a_rating_is_still_recognised(
    client: TestClient, body: dict[str, Any], saved: Any
) -> None:
    rate(client, saved, 3)

    again = client.post("/api/v1/meals", json=body)

    assert (again.status_code, again.json()) == (200, saved | {"rating": 3})


def test_a_rating_does_not_affect_progress(client: TestClient, saved: Any) -> None:
    before = client.get("/api/v1/progress").json()

    rate(client, saved, 1)

    assert before["today"] == str(TODAY)
    assert client.get("/api/v1/progress").json() == before


def test_another_site_cannot_rate_an_entry(
    client: TestClient, database: Database, saved: Any
) -> None:
    response = client.put(
        f"{url(saved)}/rating", json={"rating": 5}, headers={"Origin": "https://evil.example"}
    )

    assert response.status_code == 403
    assert ratings(database) == [None]


def test_a_rating_waits_for_a_removal_and_then_finds_nothing(
    client: TestClient, database: Database, saved: Any
) -> None:
    with ThreadPoolExecutor(max_workers=1) as pool:
        with database.session() as db, db.begin():
            service.remove_meal(db, uuid.UUID(saved["id"]), datetime.now(UTC))
            db.flush()
            rating = pool.submit(rate, client, saved, 5)
            with pytest.raises(FutureTimeout):
                rating.result(timeout=0.5)  # it waits for the removal to finish
        response = rating.result(timeout=10)

    assert response.status_code == 404
    assert ratings(database) == [None]


@pytest.mark.parametrize("rating", [0, 6])
def test_the_database_rejects_a_rating_out_of_range(
    database: Database, saved: Any, rating: int
) -> None:
    with database.session() as db, pytest.raises(IntegrityError):
        db.execute(text("UPDATE meal SET rating = :rating"), {"rating": rating})


@pytest.mark.parametrize("removed", [False, True])
def test_downgrading_0007_never_deletes_a_rating(
    alembic_config: Config, client: TestClient, database: Database, saved: Any, removed: bool
) -> None:
    rate(client, saved, 5)
    if removed:
        client.delete(url(saved))

    with pytest.raises(DBAPIError, match="would delete them"):
        command.downgrade(alembic_config, "0006")

    command.check(alembic_config)  # the failed downgrade changed nothing
    assert ratings(database) == [5]
