from calendar import monthrange
from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Path, Response
from starlette.responses import JSONResponse

from app.db import Database
from app.entries import service
from app.errors import future_date, problem
from app.targets import service as targets

# YYYY-MM. Year 0 is not a date, so a year cannot start with 0.
Month = Annotated[str, Path(pattern=r"^[1-9][0-9]{3}-(0[1-9]|1[0-2])$")]


def register_entry_routes(app: FastAPI, database: Database) -> None:
    def now() -> datetime:
        return datetime.now(service.ZONE)

    @app.post("/api/v1/meals", response_model=service.MealView, status_code=201)
    def create_meal(new: service.NewMeal, response: Response) -> service.MealView | JSONResponse:
        if new.day is not None and new.day > now().date():
            return future_date("body.day")
        try:
            with database.session() as db, db.begin():
                meal, created = service.create_meal(db, new, now())
        except service.IdReused:
            return problem(
                409,
                "meal_id_reused",
                "An entry with this ID was already saved with different content",
            )
        if not created:
            response.status_code = 200  # the same save, sent again
        return meal

    def meal_not_found() -> JSONResponse:
        return problem(404, "meal_not_found", "This meal does not exist or was removed")

    @app.get("/api/v1/meals/{meal_id}", response_model=service.MealView)
    def read_meal(meal_id: UUID) -> service.MealView | JSONResponse:
        try:
            with database.session() as db:
                return service.read_meal(db, meal_id)
        except service.MealNotFound:
            return meal_not_found()

    @app.put("/api/v1/meals/{meal_id}", response_model=service.MealView)
    def edit_meal(meal_id: UUID, edit: service.MealEdit) -> service.MealView | JSONResponse:
        try:
            with database.session() as db, db.begin():
                return service.edit_meal(db, meal_id, edit, now())
        except service.MealNotFound:
            return meal_not_found()
        except service.ItemIdTaken:
            return problem(
                422,
                "item_id_taken",
                "An item ID belongs to another meal",
                errors=[{"field": "body.items", "message": "an item belongs to another meal"}],
            )

    @app.put("/api/v1/meals/{meal_id}/rating", response_model=service.MealView)
    def rate_meal(meal_id: UUID, body: service.RatingSave) -> service.MealView | JSONResponse:
        try:
            with database.session() as db, db.begin():
                return service.rate_meal(db, meal_id, body.rating)
        except service.MealNotFound:
            return meal_not_found()

    @app.delete("/api/v1/meals/{meal_id}", status_code=204, response_model=None)
    def remove_meal(meal_id: UUID) -> Response:
        try:
            with database.session() as db, db.begin():
                service.remove_meal(db, meal_id, now())
        except service.MealNotFound:
            return meal_not_found()
        return Response(status_code=204)

    @app.get("/api/v1/days/{day}/meals", response_model=service.DayMeals)
    def read_day_meals(day: date) -> service.DayMeals | JSONResponse:
        if day > now().date():
            return future_date()
        with database.session() as db:
            return service.day_meals(db, day)

    @app.get("/api/v1/calendar/{month}", response_model=service.MonthView)
    def read_month(month: Month) -> service.MonthView | JSONResponse:
        first = date.fromisoformat(f"{month}-01")
        today = now().date()
        if first > today:
            return future_date("path.month")
        last = min(first.replace(day=monthrange(first.year, first.month)[1]), today)
        with database.session() as db:
            # Meals are read first, as everywhere: a downgrade locks the tables in this order.
            logged = service.logged_days(db, first, last)
            gym = targets.gym_days(db, first, last)
        return service.MonthView(month=month, logged=logged, gym=gym)
