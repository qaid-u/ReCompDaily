"""One error shape for the API: application/problem+json (RFC 9457)."""

import logging
import uuid
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


def problem(
    status: int,
    code: str,
    title: str,
    errors: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    return JSONResponse(
        {
            "status": status,
            "title": title,
            "code": code,
            "errors": errors or [],
            "request_id": request_id or str(uuid.uuid4()),
        },
        status_code=status,
        media_type="application/problem+json",
        headers={**(headers or {}), "Cache-Control": "no-store"},
    )


def future_date(field: str = "path.day") -> JSONResponse:
    return problem(
        422,
        "future_date",
        "A future date cannot be used",
        errors=[{"field": field, "message": "must be today or earlier"}],
    )


async def _http_error(request: Request, error: HTTPException) -> JSONResponse:
    phrase = HTTPStatus(error.status_code).phrase
    code = phrase.lower().replace(" ", "_")
    headers = dict(error.headers) if error.headers else None
    return problem(error.status_code, code, phrase, headers=headers)


async def _validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    # Only the field and message: the submitted value is never echoed back.
    fields = [
        {"field": ".".join(str(part) for part in item["loc"]), "message": item["msg"]}
        for item in error.errors()
    ]
    return problem(422, "validation_error", "Check the highlighted fields", errors=fields)


async def _unhandled_error(request: Request, error: Exception) -> JSONResponse:
    request_id = str(uuid.uuid4())  # logged, so a reported error can be found
    logger.error("unhandled error: %s request_id=%s", type(error).__name__, request_id)
    return problem(500, "internal_error", "Something went wrong", request_id=request_id)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, _http_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unhandled_error)
