from collections.abc import Callable

from fastapi import FastAPI
from starlette.responses import JSONResponse

from app.ai.estimate import BadOutput, Estimate, EstimateRequest, read_output
from app.ai.fake import build_provider
from app.ai.provider import EstimateProvider, MealInput, ProviderError, ProviderTimeout
from app.config import Settings
from app.errors import problem


def register_ai_routes(
    app: FastAPI,
    settings: Settings,
    make_provider: Callable[[Settings], EstimateProvider] = build_provider,
) -> None:
    provider: EstimateProvider | None = None

    @app.post("/api/v1/estimates", response_model=Estimate)
    def estimate(request: EstimateRequest) -> Estimate | JSONResponse:
        """A draft from meal text. Saves nothing. Each call is one provider call, never retried."""
        nonlocal provider
        # 0 disables AI. The daily cap itself is not enforced until T-09.
        if settings.ai_daily_call_limit == 0:
            return problem(503, "ai_disabled", "AI estimates are turned off")
        try:
            provider = provider or make_provider(settings)
        except RuntimeError:
            return problem(503, "ai_disabled", "AI estimates are not available")
        try:
            result = provider.estimate(MealInput(text=request.text))
        except ProviderTimeout:
            return problem(504, "estimate_timeout", "The estimate took too long")
        except ProviderError:
            return problem(502, "estimate_failed", "The estimate could not be made")
        try:
            return read_output(result.raw_output)
        except BadOutput:
            return problem(502, "estimate_invalid", "The estimate could not be used")
