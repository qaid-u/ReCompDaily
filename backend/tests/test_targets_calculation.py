"""The approved rules (docs/TARGETS.md). AC-004's examples; all people are invented."""

from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from app.targets.calculation import (
    Macros,
    NoCalculatedTarget,
    TargetInputs,
    calculate_targets,
)

A: dict[str, Any] = {
    "weight_kg": "70",
    "height_cm": "170",
    "age_years": 30,
    "sex": "male",
    "daily_activity": "mostly_sitting",
    "training_days_per_week": 4,
    "session_minutes": 60,
    "intensity": "moderate",
    "fat_loss_rate_pct": "0.25",
}
B: dict[str, Any] = {
    "weight_kg": "60",
    "height_cm": "160",
    "age_years": 28,
    "sex": "female",
    "daily_activity": "some_walking",
    "training_days_per_week": 3,
    "session_minutes": 45,
    "intensity": "light",
    "fat_loss_rate_pct": "0.5",
}
C: dict[str, Any] = {
    "weight_kg": "50",
    "height_cm": "155",
    "age_years": 45,
    "sex": "female",
    "daily_activity": "mostly_sitting",
    "training_days_per_week": 2,
    "session_minutes": 30,
    "intensity": "vigorous",
    "fat_loss_rate_pct": "0.75",
    "body_fat_pct": "30",
}


def inputs(base: dict[str, Any], **changes: Any) -> TargetInputs:
    return TargetInputs(**(base | changes))


def macros(kcal: int, protein: int, carbs: int, fat: int) -> Macros:
    return Macros(Decimal(kcal), Decimal(protein), Decimal(carbs), Decimal(fat))


@pytest.mark.parametrize(
    ("person", "rest", "gym", "average", "floored"),
    [
        (A, (1910, 126, 232, 53), (2190, 126, 302, 53), 2070, False),
        (B, (1554, 108, 184, 43), (1666, 108, 212, 43), 1602, False),
        # Protein is 2.3 x 35 = 80.5, which must round up (binary floats can round down).
        (C, (1200, 81, 145, 33), (1325, 81, 176, 33), 1236, True),
    ],
    ids=["A", "B", "C"],
)
def test_worked_examples(
    person: dict[str, Any],
    rest: tuple[int, int, int, int],
    gym: tuple[int, int, int, int],
    average: int,
    floored: bool,
) -> None:
    result = calculate_targets(inputs(person))

    assert result.rest == macros(*rest)
    assert result.gym == macros(*gym)
    assert result.weekly_average_kcal == average
    assert result.floor_applied is floored


def test_training_days_change_only_the_weekly_average() -> None:
    none, daily = (calculate_targets(inputs(A, training_days_per_week=d)) for d in (0, 7))

    assert (none.rest, none.gym) == (daily.rest, daily.gym)
    assert none.weekly_average_kcal == none.rest.kcal
    assert daily.weekly_average_kcal == daily.gym.kcal


def test_the_male_floor_is_higher() -> None:
    result = calculate_targets(inputs(C, sex="male"))

    assert result.floor_applied
    assert result.rest.kcal == 1500
    assert result.gym.kcal == 1625


def test_no_target_when_protein_and_fat_exceed_the_calories() -> None:
    with pytest.raises(NoCalculatedTarget):
        calculate_targets(inputs(A, weight_kg="300", age_years=60, fat_loss_rate_pct="0.75"))


def test_the_default_rate_is_a_quarter_percent() -> None:
    without_rate = {k: v for k, v in A.items() if k != "fat_loss_rate_pct"}
    assert TargetInputs(**without_rate).fat_loss_rate_pct == Decimal("0.25")


@pytest.mark.parametrize("age", [19, 78])
def test_the_age_limits_are_allowed(age: int) -> None:
    calculate_targets(inputs(A, age_years=age))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("weight_kg", "0"),
        ("weight_kg", "-70"),
        ("weight_kg", "1000"),
        ("weight_kg", "70.005"),
        ("weight_kg", "NaN"),
        ("weight_kg", "Infinity"),
        ("height_cm", "0"),
        ("height_cm", "abc"),
        ("age_years", 18),
        ("age_years", 79),
        ("age_years", "30.5"),
        ("sex", "other"),
        ("daily_activity", "athlete"),
        ("training_days_per_week", -1),
        ("training_days_per_week", 8),
        ("session_minutes", -1),
        ("session_minutes", 1441),
        ("intensity", "extreme"),
        ("fat_loss_rate_pct", "1"),
        ("fat_loss_rate_pct", "-0.25"),
        ("body_fat_pct", "0"),
        ("body_fat_pct", "100"),
        ("unknown_field", 1),
    ],
)
def test_invalid_inputs_are_rejected_with_the_field(field: str, value: object) -> None:
    with pytest.raises(ValidationError) as error:
        inputs(A, **{field: value})
    assert [item["loc"] for item in error.value.errors()] == [(field,)]


@pytest.mark.parametrize("field", [name for name in A if name != "fat_loss_rate_pct"])
def test_every_required_factor_is_required(field: str) -> None:
    with pytest.raises(ValidationError):
        TargetInputs(**{k: v for k, v in A.items() if k != field})


def test_training_days_need_a_session_length() -> None:
    with pytest.raises(ValidationError, match="session_minutes"):
        inputs(A, session_minutes=0)
    inputs(A, session_minutes=0, training_days_per_week=0)
