import logging
import time
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from app.ai.estimate import BadOutput, Estimate, EstimateRequest, read_output
from app.ai.fake import build_provider
from app.ai.photo import MAX_BYTES, BadPhoto, clean_photo
from app.ai.provider import EstimateProvider, MealInput, ProviderError, ProviderTimeout
from app.ai.usage import Meter
from app.config import Settings
from app.db import Database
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

    def run(meal: MealInput, input_type: str) -> Estimate | JSONResponse:
        """Reserve one call, make it once, check the answer. Never retried."""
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
                input_type,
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
            result = provider.estimate(meal)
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

    @app.post("/api/v1/estimates", response_model=Estimate)
    def estimate(request: EstimateRequest) -> Estimate | JSONResponse:
        """A draft from meal text. Saves nothing."""
        return run(MealInput(text=request.text), "text")

    @app.post("/api/v1/estimates/photo", response_model=Estimate)
    async def estimate_photo(request: Request) -> Estimate | JSONResponse:
        """A draft from a JPEG body. Checked first, kept only in memory, never saved."""
        if request.headers.get("content-type") != "image/jpeg":
            return problem(415, "photo_invalid", "The photo must be a JPEG")
        declared = request.headers.get("content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > MAX_BYTES):
            return problem(413, "photo_too_large", "The photo is too large")
        data = bytearray()
        async for chunk in request.stream():  # the real size counts, not the declared one
            data += chunk
            if len(data) > MAX_BYTES:
                return problem(413, "photo_too_large", "The photo is too large")
        try:
            image = await run_in_threadpool(clean_photo, bytes(data))
        except BadPhoto:
            return problem(422, "photo_invalid", "The photo could not be read")
        return await run_in_threadpool(run, MealInput(image=image), "photo")


class AiUsage(BaseModel):
    today: int  # calls reserved today (failures count)
    limit: int  # 0 means AI is off
    tokens_in_today: int
    tokens_out_today: int
    tokens_in_total: int
    tokens_out_total: int


_USAGE = text(
    """
    SELECT
      COALESCE((SELECT attempts FROM ai_daily_counter WHERE local_date = :day), 0),
      COALESCE(SUM(tokens_in) FILTER (WHERE local_date = :day), 0),
      COALESCE(SUM(tokens_out) FILTER (WHERE local_date = :day), 0),
      COALESCE(SUM(tokens_in), 0),
      COALESCE(SUM(tokens_out), 0)
    FROM ai_usage_log
    """
)


def register_ai_usage_route(app: FastAPI, settings: Settings, database: Database) -> None:
    @app.get("/api/v1/ai-usage")
    def ai_usage() -> AiUsage:
        """Read-only counts for the Add meal screen. Changes nothing."""
        with database.session() as db:
            row = db.execute(_USAGE, {"day": datetime.now(ZONE).date()}).one()
        return AiUsage(
            today=int(row[0]),
            limit=settings.ai_daily_call_limit,
            tokens_in_today=int(row[1]),
            tokens_out_today=int(row[2]),
            tokens_in_total=int(row[3]),
            tokens_out_total=int(row[4]),
        )
