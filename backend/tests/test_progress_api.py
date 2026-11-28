"""Streaks, XP, badges and today's comparison, all worked out from the stored records."""

from datetime import date, datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from app.config import Settings
from app.db import Database
from app.entries import service as entries
from app.main import create_app
from app.progress import service
from app.targets import service as targets
from tests.helpers import ORIGIN
from tests.test_entries_api import RICE, TODAY, added, meal, save_at
from tests.test_targets_calculation import A

# Round targets, so that every bound is easy to read. Gym days have double of each.
REST = {"kcal": "2000", "protein_g": "100", "carbs_g": "200", "fat_g": "50"}
GYM = {"kcal": "4000", "protein_g": "200", "carbs_g": "400", "fat_g": "100"}
NOTHING = dict.fromkeys(entries.VALUES, "0")
BADGE_GOALS = {
    "first_meal": 1,
    "streak_3": 3,
    "streak_7": 7,
    "streak_30": 30,
    "protein_day": 1,
    "full_day": 1,
    "full_days_10": 10,
}


@pytest.fixture
def client(settings: Settings, database: Database) -> TestClient:
    return TestClient(create_app(settings), headers={"Origin": ORIGIN})


def log(database: Database, days_ago: int, **eaten: str) -> entries.MealView:
    """Stores an entry on that day. The API only makes entries dated now."""
    day = TODAY - timedelta(days=days_ago)
    noon = datetime.combine(day, time(12), entries.ZONE)
    return save_at(database, noon, RICE | NOTHING | eaten)


def set_targets(
    database: Database,
    days_ago: int,
    rest: dict[str, str] = REST,
    gym: dict[str, str] = GYM,
) -> None:
    save = targets.TargetSave.model_validate({"inputs": A, "overrides": {"rest": rest, "gym": gym}})
    with database.session() as db, db.begin():
        targets.save_targets(db, save, TODAY - timedelta(days=days_ago))


def set_gym(database: Database, days_ago: int) -> None:
    with database.session() as db, db.begin():
        targets.set_day_type(db, TODAY - timedelta(days=days_ago), "gym")


def progress(client: TestClient) -> Any:
    response = client.get("/api/v1/progress")
    assert response.status_code == 200
    return response.json()


def badges(body: Any) -> dict[str, tuple[bool, int]]:
    return {badge["id"]: (badge["earned"], badge["progress"]) for badge in body["badges"]}


def test_with_no_records_everything_is_empty(client: TestClient) -> None:
    response = client.get("/api/v1/progress")

    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "today": str(TODAY),
        "streak": {"current": 0, "best": 0, "logged_today": False},
        "xp": 0,
        "level": 1,
        "level_xp": 0,
        "level_size": 200,
        "days_logged": 0,
        "badges": [
            {"id": badge_id, "earned": False, "progress": 0, "goal": goal}
            for badge_id, goal in BADGE_GOALS.items()
        ],
        "comparison": None,
    }


def test_a_day_gives_xp_once_however_many_entries_it_has(client: TestClient) -> None:
    client.post("/api/v1/meals", json=meal(RICE))
    client.post("/api/v1/meals", json=meal(RICE))

    body = progress(client)

    assert (body["xp"], body["days_logged"]) == (20, 1)
    assert badges(body)["first_meal"] == (True, 1)


@pytest.mark.parametrize(
    ("days", "xp", "level", "level_xp"),
    [(1, 20, 1, 20), (9, 180, 1, 180), (10, 200, 2, 0), (11, 220, 2, 20), (21, 420, 3, 20)],
)
def test_the_level_follows_the_xp(
    client: TestClient, database: Database, days: int, xp: int, level: int, level_xp: int
) -> None:
    for days_ago in range(days):
        log(database, days_ago, kcal="100")

    body = progress(client)

    found = (body["xp"], body["level"], body["level_xp"], body["level_size"])
    assert found == (xp, level, level_xp, 200)


@pytest.mark.parametrize(
    ("value", "eaten", "counts"),
    [
        (value, eaten, counts)
        for value, below, lowest, highest, above in [
            ("kcal", "1799.99", "1800", "2200", "2200.01"),
            ("protein_g", "89.99", "90", "130", "130.01"),
            ("carbs_g", "159.99", "160", "240", "240.01"),
            ("fat_g", "39.99", "40", "60", "60.01"),
        ]
        for eaten, counts in [(below, False), (lowest, True), (highest, True), (above, False)]
    ],
)
def test_each_range_includes_its_bounds_and_nothing_outside(
    client: TestClient, database: Database, value: str, eaten: str, counts: bool
) -> None:
    set_targets(database, 1)
    log(database, 1, **{value: eaten})

    body = progress(client)

    assert body["xp"] == (30 if counts else 20)
    assert badges(body)["protein_day"][0] is (counts and value == "protein_g")
    assert badges(body)["full_day"] == (False, 0)


def test_a_days_total_over_all_its_entries_is_what_is_judged(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 1)
    log(database, 1, protein_g="45")
    log(database, 1, protein_g="45")

    assert progress(client)["xp"] == 30


def test_all_four_on_target_earns_each_reward_and_the_badges(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 3)
    log(database, 1, **REST)

    body = progress(client)

    assert body["xp"] == 20 + 4 * 10
    assert badges(body)["protein_day"] == (True, 1)
    assert badges(body)["full_day"] == (True, 1)
    assert badges(body)["full_days_10"] == (False, 1)


def test_three_values_on_target_is_not_a_full_day(client: TestClient, database: Database) -> None:
    set_targets(database, 1)
    log(database, 1, **(REST | {"fat_g": "61"}))

    body = progress(client)

    assert body["xp"] == 20 + 3 * 10
    assert badges(body)["full_day"] == (False, 0)


@pytest.mark.parametrize(("full_days", "expected"), [(9, (False, 9)), (11, (True, 10))])
def test_ten_full_days_earn_a_badge_and_progress_stops_at_the_goal(
    client: TestClient, database: Database, full_days: int, expected: tuple[bool, int]
) -> None:
    set_targets(database, full_days)
    for days_ago in range(1, full_days + 1):
        log(database, days_ago, **REST)

    body = progress(client)

    assert badges(body)["full_days_10"] == expected
    assert badges(body)["full_day"] == (True, 1)
    assert body["xp"] == 60 * full_days


def test_today_counts_as_logged_but_its_targets_are_not_rewarded_yet(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 0)
    client.post("/api/v1/meals", json=meal(RICE | REST))

    body = progress(client)

    assert (body["xp"], body["streak"]["logged_today"]) == (20, True)
    assert badges(body)["protein_day"] == (False, 0)
    assert badges(body)["full_day"] == (False, 0)


def test_days_before_the_first_target_earn_no_target_reward(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 1)
    log(database, 2, **REST)
    log(database, 1, **REST)

    body = progress(client)

    assert body["xp"] == 20 + 60
    assert badges(body)["full_days_10"] == (False, 1)


def test_each_day_is_judged_by_the_target_in_effect_then(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 5)
    set_targets(database, 2, rest=GYM)  # doubled from two days ago
    log(database, 3, **REST)
    log(database, 2, **REST)  # half of the new target

    assert progress(client)["xp"] == 2 * 20 + 40


def test_the_day_type_changes_the_result(client: TestClient, database: Database) -> None:
    set_targets(database, 1)
    log(database, 1, **GYM)
    assert progress(client)["xp"] == 20

    set_gym(database, 1)

    assert progress(client)["xp"] == 60


def test_a_target_of_zero_never_counts(client: TestClient, database: Database) -> None:
    set_targets(database, 1, rest=NOTHING)
    log(database, 1)

    assert progress(client)["xp"] == 20


@pytest.mark.parametrize(
    ("logged", "current", "best", "logged_today"),
    [
        ([0], 1, 1, True),
        ([0, 1, 2], 3, 3, True),
        ([1, 2, 3], 3, 3, False),  # today is not over, so yesterday's streak stands
        ([2, 3, 4], 0, 3, False),
        ([0, 2, 3], 1, 2, True),
        ([0, 1, 5, 6, 7, 8, 9, 12], 2, 5, True),
    ],
)
def test_streaks(
    client: TestClient,
    database: Database,
    logged: list[int],
    current: int,
    best: int,
    logged_today: bool,
) -> None:
    for days_ago in logged:
        log(database, days_ago)

    body = progress(client)

    assert body["streak"] == {"current": current, "best": best, "logged_today": logged_today}
    assert body["days_logged"] == len(logged)


@pytest.mark.parametrize(
    ("run", "expected"),
    [
        (2, [(False, 2), (False, 2), (False, 2)]),
        (3, [(True, 3), (False, 3), (False, 3)]),
        (7, [(True, 3), (True, 7), (False, 7)]),
        (31, [(True, 3), (True, 7), (True, 30)]),
    ],
)
def test_streak_badges_follow_the_best_streak_even_after_it_ends(
    client: TestClient, database: Database, run: int, expected: list[tuple[bool, int]]
) -> None:
    for days_ago in range(5, 5 + run):
        log(database, days_ago)

    body = progress(client)

    assert body["streak"]["current"] == 0
    assert [badges(body)[name] for name in ("streak_3", "streak_7", "streak_30")] == expected


def test_removed_entries_and_items_are_ignored(client: TestClient, database: Database) -> None:
    set_targets(database, 3)
    # Yesterday: an edit removes one of two items, which leaves protein on target.
    noon = datetime.combine(TODAY - timedelta(days=1), time(12), entries.ZONE)
    protein = RICE | NOTHING | {"protein_g": "100"}
    edited = save_at(database, noon, protein, protein)
    kept = edited.items[0].model_dump(mode="json")
    assert client.put(f"/api/v1/meals/{edited.id}", json={"items": [kept]}).status_code == 200
    # A removed entry adds nothing to yesterday, and does not make its own day logged.
    for days_ago in (0, 1, 2):
        removed = log(database, days_ago, protein_g="100")
        assert client.delete(f"/api/v1/meals/{removed.id}").status_code == 204

    body = progress(client)

    assert (body["xp"], body["days_logged"]) == (30, 1)
    assert body["streak"] == {"current": 1, "best": 1, "logged_today": False}
    assert body["comparison"]["values"]["protein_g"]["eaten"] == "0.00"


def test_a_replaced_item_counts_in_place_of_the_removed_one(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 1)
    saved = log(database, 1, protein_g="10")
    replacement = added(RICE | NOTHING | {"protein_g": "100"})
    client.put(f"/api/v1/meals/{saved.id}", json={"items": [replacement]})

    assert progress(client)["xp"] == 30


def test_an_entry_dated_after_today_is_ignored(client: TestClient, database: Database) -> None:
    log(database, -1)

    body = progress(client)

    assert (body["xp"], body["days_logged"], body["streak"]["best"]) == (0, 0, 0)


def value_comparison(
    eaten: str, target: str, difference: str, status: str, percent: int
) -> dict[str, Any]:
    return {
        "eaten": eaten,
        "target": target,
        "difference": difference,
        "status": status,
        "percent": percent,
    }


def test_todays_comparison(client: TestClient, database: Database) -> None:
    set_targets(database, 0)
    eaten = {"kcal": "1037", "protein_g": "100", "carbs_g": "200.01", "fat_g": "49.99"}
    client.post("/api/v1/meals", json=meal(RICE | eaten))

    assert progress(client)["comparison"] == {
        "day_type": "rest",
        "values": {
            # 51.85 percent, rounded down.
            "kcal": value_comparison("1037.00", "2000.00", "963.00", "left", 51),
            "protein_g": value_comparison("100.00", "100.00", "0.00", "on_target", 100),
            "carbs_g": value_comparison("200.01", "200.00", "0.01", "over", 100),
            "fat_g": value_comparison("49.99", "50.00", "0.01", "left", 99),
        },
    }


def test_the_comparison_uses_todays_day_type_and_needs_no_entry(
    client: TestClient, database: Database
) -> None:
    set_targets(database, 4)
    set_gym(database, 0)

    comparison = progress(client)["comparison"]

    assert comparison["day_type"] == "gym"
    assert comparison["values"]["kcal"] == value_comparison("0.00", "4000.00", "4000.00", "left", 0)


@pytest.mark.parametrize(
    ("eaten", "status", "percent"), [("0", "on_target", 0), ("5", "over", 100)]
)
def test_the_comparison_with_a_target_of_zero(
    client: TestClient, database: Database, eaten: str, status: str, percent: int
) -> None:
    set_targets(database, 0, rest=NOTHING)
    client.post("/api/v1/meals", json=meal(RICE | NOTHING | {"fat_g": eaten}))

    fat = progress(client)["comparison"]["values"]["fat_g"]

    assert (fat["target"], fat["status"], fat["percent"]) == ("0.00", status, percent)


def test_more_logged_days_need_no_more_queries(client: TestClient, database: Database) -> None:
    set_targets(database, 20)

    def queries() -> int:
        seen: list[str] = []

        def record(*args: Any) -> None:
            seen.append(args[2])

        event.listen(Engine, "before_cursor_execute", record)
        try:
            progress(client)
        finally:
            event.remove(Engine, "before_cursor_execute", record)
        return len(seen)

    log(database, 1)
    for_one_day = queries()
    for days_ago in range(2, 12):
        log(database, days_ago)

    assert 0 < queries() == for_one_day


def stored(database: Database) -> dict[str, list[str]]:
    """Every row with its xmin, which changes even when a write keeps the values."""
    with database.session() as db:
        return {
            table: sorted(
                str(row)
                for row in db.execute(text(f"SELECT xmin, * FROM {table}"))  # noqa: S608
            )
            for table in ("meal", "meal_item", "target_set", "day_setting")
        }


def test_reading_progress_writes_nothing(client: TestClient, database: Database) -> None:
    set_targets(database, 2)
    log(database, 1, **REST)  # today has no entry and no day setting
    before = stored(database)

    progress(client)

    assert stored(database) == before


def test_progress_is_read_from_one_snapshot_that_cannot_be_written(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []
    read = service.progress

    def check_then_read(db: Any, today: date) -> Any:
        for setting in ("transaction_read_only", "transaction_isolation"):
            seen.append(db.scalar(text(f"SHOW {setting}")))
        return read(db, today)

    monkeypatch.setattr(service, "progress", check_then_read)
    progress(client)

    assert seen == ["on", "repeatable read"]
