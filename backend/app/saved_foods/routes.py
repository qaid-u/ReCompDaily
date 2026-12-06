from datetime import datetime

from fastapi import FastAPI
from starlette.responses import JSONResponse

from app.db import Database
from app.entries.service import ZONE
from app.errors import problem
from app.saved_foods import service


def register_saved_food_routes(app: FastAPI, database: Database) -> None:
    @app.get("/api/v1/saved-foods", response_model=list[service.SavedFoodView])
    def read_saved_foods() -> list[service.SavedFoodView]:
        with database.session() as db:
            return service.list_saved_foods(db)

    @app.post("/api/v1/saved-foods", response_model=service.SavedFoodView, status_code=201)
    def create_saved_food(new: service.NewSavedFood) -> service.SavedFoodView | JSONResponse:
        try:
            with database.session() as db, db.begin():
                return service.create_saved_food(db, new, datetime.now(ZONE))
        except service.NameTaken:
            return problem(
                409,
                "saved_food_name_taken",
                "A saved food with this name already exists",
                errors=[{"field": "body.name", "message": "this name is already used"}],
            )
