from typing import Literal

from app.ai.gemini import GeminiProvider
from app.ai.provider import (
    EstimateProvider,
    MealInput,
    ProviderError,
    ProviderResult,
    ProviderTimeout,
)
from app.config import Settings

FakeMode = Literal["success", "bad_output", "timeout", "error"]

SAMPLE_OUTPUT = (
    '{"items": [{"name": "Sample food", "quantity": 1, "unit": "plate", '
    '"kcal": 400, "protein_g": 20, "carbs_g": 50, "fat_g": 13}]}'
)


class FakeProvider:
    """Canned results for tests and development. Makes no network calls."""

    def __init__(self, mode: FakeMode = "success") -> None:
        self.mode = mode
        self.calls = 0

    def estimate(self, meal: MealInput) -> ProviderResult:
        self.calls += 1
        if self.mode == "timeout":
            raise ProviderTimeout("fake timeout")
        if self.mode == "error":
            raise ProviderError("fake error")
        output = SAMPLE_OUTPUT if self.mode == "success" else "not json"
        return ProviderResult(raw_output=output, model="fake")


def build_provider(settings: Settings) -> EstimateProvider:
    if settings.ai_provider == "gemini":
        if settings.ai_provider_key is None or not settings.ai_model:
            raise RuntimeError("AI_PROVIDER_KEY and AI_MODEL are needed for gemini")
        return GeminiProvider(settings.ai_provider_key, settings.ai_model)
    if settings.ai_provider != "fake":
        raise RuntimeError("unknown AI provider")
    if settings.app_env == "production":
        raise RuntimeError("the fake AI provider is not allowed in production")
    return FakeProvider()
