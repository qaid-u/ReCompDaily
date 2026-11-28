from datetime import date, datetime

from fastapi import FastAPI
from starlette.responses import JSONResponse

from app.db import Database
from app.entries.service import ZONE
from app.errors import future_date
from app.weight import service


def register_weight_routes(app: FastAPI, database: Database) -> None:
    def today() -> date:
        return datetime.now(ZONE).date()

    @app.get("/api/v1/weights")
    def read_weights() -> service.Weights:
        with database.session() as db:
            return service.weights(db, today())

    @app.put("/api/v1/weights/{day}", response_model=service.Weights)
    def save_weight(day: date, body: service.WeightSave) -> service.Weights | JSONResponse:
        now = today()
        if day > now:
            return future_date()
        with database.session() as db, db.begin():
            service.save_weight(db, day, body.weight_kg)
            return service.weights(db, now)
