from datetime import date, datetime

from fastapi import FastAPI, Response
from starlette.responses import JSONResponse

from app.db import Database
from app.entries import service
from app.errors import future_date, problem


def register_entry_routes(app: FastAPI, database: Database) -> None:
    def now() -> datetime:
        return datetime.now(service.ZONE)

    @app.post("/api/v1/meals", response_model=service.MealView, status_code=201)
    def create_meal(new: service.NewMeal, response: Response) -> service.MealView | JSONResponse:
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

    @app.get("/api/v1/days/{day}/meals", response_model=service.DayMeals)
    def read_day_meals(day: date) -> service.DayMeals | JSONResponse:
        if day > now().date():
            return future_date()
        with database.session() as db:
            return service.day_meals(db, day)
