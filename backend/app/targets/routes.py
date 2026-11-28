from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict
from starlette.responses import JSONResponse

from app.config import Settings
from app.db import Database
from app.errors import problem
from app.targets import service


class CurrentTargets(BaseModel):
    today: date  # the app's date, so the browser does not have to work it out
    target: service.TargetView | None


class DayTypeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day_type: service.DayType


def _future_date() -> JSONResponse:
    return problem(
        422,
        "future_date",
        "A future date cannot be used",
        errors=[{"field": "path.day", "message": "must be today or earlier"}],
    )


def register_target_routes(app: FastAPI, settings: Settings, database: Database) -> None:
    zone = ZoneInfo(settings.app_tz)

    def today() -> date:
        return datetime.now(zone).date()

    @app.get("/api/v1/targets")
    def read_targets() -> CurrentTargets:
        day = today()
        with database.session() as db:
            return CurrentTargets(today=day, target=service.target_view(db, day))

    @app.put("/api/v1/targets", response_model=service.TargetView)
    def save_targets(save: service.TargetSave) -> service.TargetView | JSONResponse:
        try:
            with database.session() as db, db.begin():
                return service.save_targets(db, save, today())
        except service.OverrideRequired as error:
            return problem(
                422,
                "override_required",
                "No target can be calculated from these inputs. Enter every override.",
                errors=[
                    {"field": f"body.{field}", "message": "required"} for field in error.missing
                ],
            )

    @app.get("/api/v1/days/{day}", response_model=service.DayView)
    def read_day(day: date) -> service.DayView | JSONResponse:
        if day > today():
            return _future_date()
        with database.session() as db:
            return service.day_view(db, day)

    @app.put("/api/v1/days/{day}/day-type", response_model=service.DayView)
    def save_day_type(day: date, body: DayTypeBody) -> service.DayView | JSONResponse:
        if day > today():
            return _future_date()
        with database.session() as db, db.begin():
            return service.set_day_type(db, day, body.day_type)
