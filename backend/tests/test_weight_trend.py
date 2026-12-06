"""AC-031 and AC-032 without a database: the trend is a pure calculation, and refusals
happen before any database use. The stored-data versions are in test_weight_api.py."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.weight.models import WeightLog
from app.weight.service import _trend
from tests.helpers import ORIGIN, make_settings
from tests.test_entries_api import TODAY

FIRST = date(2026, 1, 1)


def rows(*readings: tuple[int, str]) -> list[WeightLog]:
    return [
        WeightLog(local_date=FIRST + timedelta(days=offset), weight_kg=Decimal(kg))
        for offset, kg in readings
    ]


def trends(data: list[WeightLog]) -> list[str]:
    return [str(_trend(data, index)) for index in range(len(data))]


def test_each_trend_point_is_the_mean_of_the_7_days_ending_on_it_ignoring_gaps() -> None:
    # Day 6 still includes day 0 (7 days: 0..6); day 7 does not; a lone reading is its own mean.
    data = rows((0, "80"), (3, "78"), (6, "70"), (7, "72"), (20, "90"))

    assert trends(data) == ["80.00", "79.00", "76.00", "73.33", "90.00"]


def test_a_day_with_no_reading_has_no_point_and_does_not_count_as_zero() -> None:
    data = rows((0, "70"), (2, "72"))  # day 1 has no reading

    assert trends(data) == ["70.00", "71.00"]


def test_the_trend_is_a_decimal_rounded_half_up() -> None:
    result = _trend(rows((0, "70.02"), (1, "70.03")), 1)

    assert result == Decimal("70.03")  # 70.025; half to even would give 70.02


@pytest.mark.parametrize("value", ["0", "-70", "-0.01", "500.01", "501"])
def test_a_bad_weight_is_refused_without_the_database(value: str) -> None:
    unconnected = TestClient(create_app(make_settings()), headers={"Origin": ORIGIN})

    response = unconnected.put(f"/api/v1/weights/{TODAY}", json={"weight_kg": value})

    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


@pytest.mark.parametrize(
    ("day", "code"),
    [(TODAY + timedelta(days=1), "future_date"), ("2026-02-30", "validation_error")],
)
def test_a_future_or_nonexistent_date_is_refused_without_the_database(
    day: object, code: str
) -> None:
    unconnected = TestClient(create_app(make_settings()), headers={"Origin": ORIGIN})

    response = unconnected.put(f"/api/v1/weights/{day}", json={"weight_kg": "70"})

    assert (response.status_code, response.json()["code"]) == (422, code)
