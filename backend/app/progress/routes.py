from datetime import datetime

from fastapi import FastAPI

from app.db import Database
from app.entries.service import ZONE
from app.progress import service


def register_progress_routes(app: FastAPI, database: Database) -> None:
    @app.get("/api/v1/progress")
    def read_progress() -> service.Progress:
        today = datetime.now(ZONE).date()
        with database.session() as db:
            # One snapshot for every table; the database refuses any write in it.
            db.connection(
                execution_options={
                    "isolation_level": "REPEATABLE READ",
                    "postgresql_readonly": True,
                }
            )
            return service.progress(db, today)
