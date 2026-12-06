"""The daily AI cap and the usage log (FR-014, PRD section 7, TH-04).

A call is reserved in Postgres before it is made, in a transaction that commits first, and
is never refunded: a failure still counts. The log holds no meal text, photo or raw output.
"""

import logging
from datetime import date
from typing import Literal, Protocol
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import Database

logger = logging.getLogger(__name__)

Status = Literal["ok", "rejected", "timeout", "error"]

# One statement, so that parallel requests cannot both take the last slot: the row lock
# makes the second wait, and it then fails the WHERE and gets no row back.
_RESERVE = text(
    """
    INSERT INTO ai_daily_counter (local_date, attempts) VALUES (:day, 1)
    ON CONFLICT (local_date) DO UPDATE SET attempts = ai_daily_counter.attempts + 1
    WHERE ai_daily_counter.attempts < :limit
    RETURNING attempts
    """
)
_LOG = text(
    """
    INSERT INTO ai_usage_log (local_date, provider, model, input_type, status)
    VALUES (:day, :provider, :model, :input_type, 'reserved') RETURNING id
    """
)
_FINISH = text(
    """
    UPDATE ai_usage_log SET status = :status, latency_ms = :latency_ms,
        tokens_in = :tokens_in, tokens_out = :tokens_out, error_code = :error_code
    WHERE id = :id
    """
)


class Meter(Protocol):
    def reserve(
        self, day: date, limit: int, provider: str, model: str, input_type: str = "text"
    ) -> UUID | None:
        """A log ID once a call is reserved, None at the cap. Raises when it cannot tell."""
        ...

    def finish(
        self,
        log_id: UUID,
        status: Status,
        latency_ms: int,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
        error_code: str | None = None,
    ) -> None: ...


class DbMeter:
    def __init__(self, database: Database) -> None:
        self._database = database

    def reserve(
        self, day: date, limit: int, provider: str, model: str, input_type: str = "text"
    ) -> UUID | None:
        if limit < 1:  # the statement below would insert the first row whatever the limit
            return None
        with self._database.session() as db, db.begin():
            if db.execute(_RESERVE, {"day": day, "limit": limit}).first() is None:
                return None
            row = db.execute(
                _LOG, {"day": day, "provider": provider, "model": model, "input_type": input_type}
            ).scalar_one()
            return UUID(str(row))

    def finish(
        self,
        log_id: UUID,
        status: Status,
        latency_ms: int,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
        error_code: str | None = None,
    ) -> None:
        # The call is already counted, so a failure here must not hide the estimate.
        try:
            with self._database.session() as db, db.begin():
                db.execute(
                    _FINISH,
                    {
                        "id": log_id,
                        "status": status,
                        "latency_ms": latency_ms,
                        "tokens_in": tokens_in,
                        "tokens_out": tokens_out,
                        "error_code": error_code,
                    },
                )
        except SQLAlchemyError as error:
            logger.warning("could not finish an AI usage row: %s", type(error).__name__)
