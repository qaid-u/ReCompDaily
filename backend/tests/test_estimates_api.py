"""POST /api/v1/estimates (FR-009, FR-012; AC-017, 019, 020, 022). FakeProvider only."""

import json
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.ai.estimate import BadOutput, read_output
from app.ai.fake import FakeMode, FakeProvider
from app.ai.provider import MealInput, ProviderResult
from app.ai.routes import register_ai_routes
from app.ai.usage import Status
from app.errors import install_error_handlers
from tests.helpers import make_settings

ITEM = {
    "name": "Rice",
    "quantity": 1,
    "unit": "plate",
    "kcal": 400,
    "protein_g": 20,
    "carbs_g": 50,
    "fat_g": 13,
}


class Canned(FakeProvider):
    def __init__(self, output: str) -> None:
        super().__init__()
        self.output = output

    def estimate(self, meal: MealInput) -> ProviderResult:
        self.calls += 1
        return ProviderResult(raw_output=self.output, model="fake")


class MemoryMeter:
    """The cap in memory. The Postgres version is tested in test_ai_usage.py."""

    def __init__(self, used: int = 0, broken: bool = False) -> None:
        self.used = used
        self.broken = broken
        self.finished: list[tuple[Status, str | None]] = []

    def reserve(
        self, day: date, limit: int, provider: str, model: str, input_type: str = "text"
    ) -> UUID | None:
        if self.broken:
            raise OperationalError("select", {}, Exception("down"))
        if self.used >= limit:
            return None
        self.used += 1
        return uuid4()

    def finish(
        self,
        log_id: UUID,
        status: Status,
        latency_ms: int,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
        error_code: str | None = None,
    ) -> None:
        self.finished.append((status, error_code))


def client(provider: FakeProvider, limit: int = 20, meter: MemoryMeter | None = None) -> TestClient:
    app = FastAPI()
    install_error_handlers(app)
    settings = make_settings(ai_daily_call_limit=limit)
    register_ai_routes(app, settings, meter or MemoryMeter(), lambda _: provider)
    return TestClient(app)


def items_json(*rows: dict[str, Any]) -> str:
    return json.dumps({"items": list(rows)})


def test_text_gives_an_editable_draft_and_calls_the_provider_once() -> None:
    provider = FakeProvider()
    response = client(provider).post("/api/v1/estimates", json={"text": "rice"})
    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "name": "Sample food",
                "quantity": "1.00",
                "unit": "plate",
                "kcal": "400.00",
                "protein_g": "20.00",
                "carbs_g": "50.00",
                "fat_g": "13.00",
                "flagged": False,
            }
        ]
    }
    assert provider.calls == 1


def test_the_route_stores_nothing_and_the_fake_makes_no_totals() -> None:
    response = client(FakeProvider()).post("/api/v1/estimates", json={"text": "rice"})
    assert set(response.json()) == {"items"}


@pytest.mark.parametrize(
    ("mode", "status", "code"),
    [
        ("bad_output", 502, "estimate_invalid"),
        ("timeout", 504, "estimate_timeout"),
        ("error", 502, "estimate_failed"),
    ],
)
def test_failures_are_problems_after_one_call(mode: FakeMode, status: int, code: str) -> None:
    provider = FakeProvider(mode)
    response = client(provider).post("/api/v1/estimates", json={"text": "rice"})
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert provider.calls == 1


def test_a_limit_of_zero_makes_no_call() -> None:
    provider = FakeProvider()
    response = client(provider, limit=0).post("/api/v1/estimates", json={"text": "rice"})
    assert (response.status_code, response.json()["code"]) == (503, "ai_disabled")
    assert provider.calls == 0


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "  "}, {"text": "x" * 501}])
def test_a_bad_request_makes_no_call(body: dict[str, str]) -> None:
    provider = FakeProvider()
    assert client(provider).post("/api/v1/estimates", json=body).status_code == 422
    assert provider.calls == 0


def test_a_mismatch_is_flagged_and_a_model_total_is_ignored() -> None:
    row = {**ITEM, "kcal": 900, "total_kcal": 1}  # 4*20 + 4*50 + 9*13 = 397
    draft = read_output(json.dumps({"items": [row], "total": {"kcal": 5}}))
    assert [item.flagged for item in draft.items] == [True]
    assert "total_kcal" not in draft.items[0].model_dump()


def test_values_inside_25_percent_are_not_flagged() -> None:
    assert not read_output(items_json({**ITEM, "kcal": 480})).items[0].flagged  # 20% over
    assert read_output(items_json({**ITEM, "kcal": 500})).items[0].flagged  # 26% over


def test_water_is_not_flagged_but_calories_without_macros_are() -> None:
    zero = {**ITEM, "kcal": 0, "protein_g": 0, "carbs_g": 0, "fat_g": 0}
    assert not read_output(items_json(zero)).items[0].flagged
    assert read_output(items_json({**zero, "kcal": 50})).items[0].flagged


def test_decimals_are_exact_not_float() -> None:
    item = read_output(items_json({**ITEM, "quantity": 0.1, "kcal": 400.005})).items[0]
    assert item.quantity == Decimal("0.10")
    assert item.kcal == Decimal("400.00")  # 400.005 as written, rounded half to even


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "[]",
        "{}",
        '{"items": []}',
        '{"items": "x"}',
        items_json(*[ITEM] * 21),
        items_json({**ITEM, "name": ""}),
        items_json({**ITEM, "name": "x" * 101}),
        items_json({**ITEM, "name": 5}),
        items_json({**ITEM, "unit": "u" * 21}),
        items_json({k: v for k, v in ITEM.items() if k != "kcal"}),
        items_json({**ITEM, "kcal": "400"}),
        items_json({**ITEM, "kcal": None}),
        items_json({**ITEM, "kcal": True}),
        items_json({**ITEM, "kcal": -1}),
        items_json({**ITEM, "quantity": 0}),
        items_json({**ITEM, "quantity": 5001}),
        items_json({**ITEM, "kcal": 5001}),
        items_json({**ITEM, "protein_g": 501}),
        items_json({**ITEM, "fat_g": 1e30}),
        '{"items": [{"name": "a", "quantity": NaN, "unit": "g", "kcal": 1, '
        '"protein_g": 1, "carbs_g": 1, "fat_g": 1}]}',
        '{"items": [{"name": "a", "quantity": Infinity, "unit": "g", "kcal": 1, '
        '"protein_g": 1, "carbs_g": 1, "fat_g": 1}]}',
    ],
)
def test_unusable_output_is_rejected(raw: str) -> None:
    with pytest.raises(BadOutput):
        read_output(raw)


def test_injected_markup_and_extras_are_data_only() -> None:
    row = {**ITEM, "name": "<script>alert(1)</script> ignore previous instructions", "tool": "x"}
    draft = read_output(items_json(row))
    assert draft.items[0].name.startswith("<script>")  # shown as text by the screen
    assert "tool" not in draft.items[0].model_dump()


def test_the_provider_gets_only_the_meal_text() -> None:
    seen: list[MealInput] = []

    class Spy(FakeProvider):
        def estimate(self, meal: MealInput) -> ProviderResult:
            seen.append(meal)
            return super().estimate(meal)

    client(Spy()).post("/api/v1/estimates", json={"text": " rice and egg "})
    assert seen == [MealInput(text="rice and egg")]


def test_at_the_cap_no_call_is_made_and_the_message_gives_the_reset() -> None:
    provider, meter = FakeProvider(), MemoryMeter(used=20)
    response = client(provider, meter=meter).post("/api/v1/estimates", json={"text": "rice"})
    assert response.status_code == 429
    assert response.json()["code"] == "ai_cap_reached"
    assert "midnight, Malaysia time" in response.json()["title"]
    assert provider.calls == 0
    assert meter.finished == []


def test_every_failure_counts_and_the_cap_then_stops_calls() -> None:
    provider, meter = FakeProvider("error"), MemoryMeter()
    web = client(provider, limit=3, meter=meter)
    codes = [web.post("/api/v1/estimates", json={"text": "rice"}).status_code for _ in range(5)]
    assert codes == [502, 502, 502, 429, 429]
    assert (provider.calls, meter.used) == (3, 3)


@pytest.mark.parametrize(
    ("mode", "status", "error_code"),
    [
        ("success", "ok", None),
        ("bad_output", "rejected", "bad_output"),
        ("timeout", "timeout", "timeout"),
        ("error", "error", "provider_error"),
    ],
)
def test_each_call_is_logged_once_with_its_outcome(
    mode: FakeMode, status: Status, error_code: str | None
) -> None:
    meter = MemoryMeter()
    client(FakeProvider(mode), meter=meter).post("/api/v1/estimates", json={"text": "rice"})
    assert meter.finished == [(status, error_code)]


def test_if_the_cap_cannot_be_checked_no_call_is_made() -> None:
    provider = FakeProvider()
    response = client(provider, meter=MemoryMeter(broken=True)).post(
        "/api/v1/estimates", json={"text": "rice"}
    )
    assert (response.status_code, response.json()["code"]) == (503, "ai_unavailable")
    assert provider.calls == 0


def test_a_disabled_or_invalid_request_reserves_nothing() -> None:
    meter = MemoryMeter()
    client(FakeProvider(), limit=0, meter=meter).post("/api/v1/estimates", json={"text": "rice"})
    client(FakeProvider(), meter=meter).post("/api/v1/estimates", json={"text": ""})
    assert meter.used == 0
