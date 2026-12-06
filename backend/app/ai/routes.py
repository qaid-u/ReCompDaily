import logging
import time
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI
from sqlalchemy.exc import SQLAlchemyError
from starlette.responses import JSONResponse

from app.ai.estimate import BadOutput, Estimate, EstimateRequest, read_output
from app.ai.fake import build_provider
from app.ai.provider import EstimateProvider, MealInput, ProviderError, ProviderTimeout
from app.ai.usage import Meter
from app.config import Settings
from app.entries.service import ZONE
from app.errors import problem

logger = logging.getLogger(__name__)


def register_ai_routes(
    app: FastAPI,
    settings: Settings,
    meter: Meter,
    make_provider: Callable[[Settings], EstimateProvider] = build_provider,
) -> None:
    provider: EstimateProvider | None = None

    @app.post("/api/v1/estimates", response_model=Estimate)
    def estimate(request: EstimateRequest) -> Estimate | JSONResponse:
        """A draft from meal text. Saves nothing. Each call is reserved first and never retried."""
        nonlocal provider
        if settings.ai_daily_call_limit == 0:  # 0 disables AI
            return problem(503, "ai_disabled", "AI estimates are turned off")
        try:
            provider = provider or make_provider(settings)
        except RuntimeError:
            return problem(503, "ai_disabled", "AI estimates are not available")
        try:
            log_id = meter.reserve(
                datetime.now(ZONE).date(),
                settings.ai_daily_call_limit,
                settings.ai_provider,
                settings.ai_model,
            )
        except SQLAlchemyError:
            # Not knowing the count means no call: the cap fails closed.
            logger.error("AI cap could not be checked")
            return problem(503, "ai_unavailable", "AI estimates are unavailable right now")
        if log_id is None:
            return problem(
                429,
                "ai_cap_reached",
                "Today's AI estimates are used up. They reset at midnight, Malaysia time",
            )
        started = time.monotonic()

        def took() -> int:
            return round((time.monotonic() - started) * 1000)

        try:
            result = provider.estimate(MealInput(text=request.text))
        except ProviderTimeout:
            meter.finish(log_id, "timeout", took(), error_code="timeout")
            return problem(504, "estimate_timeout", "The estimate took too long")
        except ProviderError:
            meter.finish(log_id, "error", took(), error_code="provider_error")
            return problem(502, "estimate_failed", "The estimate could not be made")
        try:
            draft = read_output(result.raw_output)
        except BadOutput:
            meter.finish(
                log_id, "rejected", took(), result.tokens_in, result.tokens_out, "bad_output"
            )
            return problem(502, "estimate_invalid", "The estimate could not be used")
        meter.finish(log_id, "ok", took(), result.tokens_in, result.tokens_out)
        return draft
