"""Gym-day and rest-day targets (FR-002), as approved in docs/TARGETS.md.

Pure code: no AI, database or network. Decimal throughout. Change FORMULA_VERSION
whenever a rule here changes, so stored targets say which rules produced them.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FORMULA_VERSION = "1"

Sex = Literal["male", "female"]
DailyActivity = Literal["mostly_sitting", "some_walking", "mostly_on_feet"]
Intensity = Literal["light", "moderate", "vigorous"]

# Daily activity does not count training.
ACTIVITY_FACTOR: dict[DailyActivity, Decimal] = {
    "mostly_sitting": Decimal("1.30"),
    "some_walking": Decimal("1.45"),
    "mostly_on_feet": Decimal("1.60"),
}
MET: dict[Intensity, Decimal] = {
    "light": Decimal("3.5"),
    "moderate": Decimal("5.0"),
    "vigorous": Decimal("6.0"),
}
FAT_LOSS_RATES = tuple(Decimal(rate) for rate in ("0", "0.25", "0.5", "0.75"))
KCAL_FLOOR: dict[Sex, Decimal] = {"male": Decimal(1500), "female": Decimal(1200)}
KCAL_PER_KG_FAT = Decimal(7700)
PROTEIN_G_PER_KG = Decimal("1.8")
PROTEIN_G_PER_LEAN_KG = Decimal("2.3")
FAT_SHARE_OF_REST_KCAL = Decimal("0.25")


class TargetInputs(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # Two decimal places and this upper bound match the numeric(5,2) columns.
    weight_kg: Decimal = Field(gt=0, le=Decimal("999.99"), decimal_places=2)
    height_cm: Decimal = Field(gt=0, le=Decimal("999.99"), decimal_places=2)
    age_years: int = Field(ge=19, le=78)
    sex: Sex
    daily_activity: DailyActivity
    training_days_per_week: int = Field(ge=0, le=7)
    session_minutes: int = Field(ge=0, le=1440)
    intensity: Intensity
    fat_loss_rate_pct: Decimal = Decimal("0.25")
    body_fat_pct: Decimal | None = Field(default=None, gt=0, lt=100, decimal_places=2)

    @field_validator("fat_loss_rate_pct")
    @classmethod
    def _offered_rate(cls, value: Decimal) -> Decimal:
        if value not in FAT_LOSS_RATES:
            raise ValueError("must be 0, 0.25, 0.5 or 0.75")
        return value

    @model_validator(mode="after")
    def _sessions_have_a_length(self) -> Self:
        if self.training_days_per_week > 0 and self.session_minutes == 0:
            raise ValueError("session_minutes must be above 0 when there are training days")
        return self


@dataclass(frozen=True)
class Macros:
    kcal: Decimal
    protein_g: Decimal
    carbs_g: Decimal
    fat_g: Decimal


@dataclass(frozen=True)
class Targets:
    rest: Macros
    gym: Macros
    weekly_average_kcal: Decimal
    # True when the minimum replaced a lower figure, so the chosen rate will not be met.
    floor_applied: bool


class NoCalculatedTarget(Exception):
    """Protein and fat alone exceed the calories. The owner has to enter an override."""


def _whole(value: Decimal) -> Decimal:
    return value.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _macros(kcal: Decimal, protein_g: Decimal, fat_g: Decimal) -> Macros:
    carbs_g = _whole((kcal - 4 * protein_g - 9 * fat_g) / 4)
    if carbs_g < 0:
        raise NoCalculatedTarget
    return Macros(kcal=kcal, protein_g=protein_g, carbs_g=carbs_g, fat_g=fat_g)


def calculate_targets(inputs: TargetInputs) -> Targets:
    weight = inputs.weight_kg

    if inputs.body_fat_pct is None:  # Mifflin-St Jeor
        sex_term = 5 if inputs.sex == "male" else -161
        bmr = 10 * weight + Decimal("6.25") * inputs.height_cm - 5 * inputs.age_years + sex_term
        protein_g = _whole(PROTEIN_G_PER_KG * weight)
    else:  # Cunningham 1991
        lean_kg = weight * (1 - inputs.body_fat_pct / 100)
        bmr = 370 + Decimal("21.6") * lean_kg
        protein_g = _whole(PROTEIN_G_PER_LEAN_KG * lean_kg)

    base = bmr * ACTIVITY_FACTOR[inputs.daily_activity]
    # Net of 1 MET, because `base` already covers that time.
    exercise = (MET[inputs.intensity] - 1) * weight * inputs.session_minutes / 60
    # Multiply before dividing, so that exact halves stay exact.
    deficit = weight * inputs.fat_loss_rate_pct * KCAL_PER_KG_FAT / 700

    floor = KCAL_FLOOR[inputs.sex]
    rest_exact = max(floor, base - deficit)
    rest_kcal = _whole(rest_exact)
    gym_kcal = _whole(rest_exact + exercise)

    fat_g = _whole(FAT_SHARE_OF_REST_KCAL * rest_kcal / 9)
    days = inputs.training_days_per_week
    return Targets(
        rest=_macros(rest_kcal, protein_g, fat_g),
        gym=_macros(gym_kcal, protein_g, fat_g),
        weekly_average_kcal=_whole((days * gym_kcal + (7 - days) * rest_kcal) / 7),
        floor_applied=base - deficit < floor,
    )
