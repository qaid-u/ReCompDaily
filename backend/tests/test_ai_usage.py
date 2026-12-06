"""The daily AI cap and usage log in Postgres (FR-014, AC-021, TH-04). Needs TEST_DATABASE_URL."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from app.ai.usage import DbMeter
from app.db import Database

DAY = date(2026, 1, 15)


def reserve(meter: DbMeter, limit: int = 20, day: date = DAY) -> bool:
    return meter.reserve(day, limit, "fake", "fake") is not None


def test_fifty_parallel_requests_with_a_cap_of_twenty_reserve_exactly_twenty(
    database: Database,
) -> None:
    meter = DbMeter(database)
    with ThreadPoolExecutor(max_workers=50) as pool:
        results = list(pool.map(lambda _: reserve(meter), range(50)))
    assert results.count(True) == 20
    with database.session() as db:
        assert db.scalar(text("SELECT attempts FROM ai_daily_counter")) == 20
        assert db.scalar(text("SELECT count(*) FROM ai_usage_log")) == 20


def test_each_day_has_its_own_count(database: Database) -> None:
    meter = DbMeter(database)
    assert [reserve(meter, 1) for _ in range(2)] == [True, False]
    assert reserve(meter, 1, date(2026, 1, 16))


def test_a_cap_of_zero_reserves_nothing_and_leaves_no_row(database: Database) -> None:
    assert DbMeter(database).reserve(DAY, 0, "fake", "fake") is None
    with database.session() as db:
        assert db.scalar(text("SELECT count(*) FROM ai_daily_counter")) == 0
        assert db.scalar(text("SELECT count(*) FROM ai_usage_log")) == 0


def test_finish_records_the_outcome_and_nothing_about_the_meal(database: Database) -> None:
    meter = DbMeter(database)
    log_id = meter.reserve(DAY, 20, "gemini", "m")
    assert log_id is not None
    meter.finish(log_id, "ok", 1234, 10, 20)
    with database.session() as db:
        row = db.execute(
            text(
                "SELECT provider, model, input_type, status, latency_ms, tokens_in, tokens_out,"
                " error_code FROM ai_usage_log"
            )
        ).one()
    assert tuple(row) == ("gemini", "m", "text", "ok", 1234, 10, 20, None)
    with database.session() as db:
        columns = db.scalars(
            text(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = 'ai_usage_log'"
            )
        ).all()
    assert not {"text", "meal_text", "input", "output", "raw_output", "photo"} & set(columns)


def test_a_call_that_never_finishes_stays_reserved_and_counted(database: Database) -> None:
    DbMeter(database).reserve(DAY, 20, "fake", "fake")
    with database.session() as db:
        assert db.scalar(text("SELECT status FROM ai_usage_log")) == "reserved"
        assert db.scalar(text("SELECT attempts FROM ai_daily_counter")) == 1


def test_row_level_security_is_on(database: Database) -> None:
    with database.session() as db:
        rows = db.execute(
            text(
                "SELECT relname, relrowsecurity FROM pg_class"
                " WHERE relname IN ('ai_daily_counter', 'ai_usage_log')"
            )
        ).all()
    assert sorted(tuple(row) for row in rows) == [
        ("ai_daily_counter", True),
        ("ai_usage_log", True),
    ]


def test_downgrading_0008_never_deletes_usage_records(
    alembic_config: Config, database: Database
) -> None:
    DbMeter(database).reserve(DAY, 20, "fake", "fake")
    try:
        with pytest.raises(Exception, match="would delete them"):
            command.downgrade(alembic_config, "0007")
        with database.session() as db:
            assert db.scalar(text("SELECT count(*) FROM ai_usage_log")) == 1
    finally:
        command.upgrade(alembic_config, "head")
