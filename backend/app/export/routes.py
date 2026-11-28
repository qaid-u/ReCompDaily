import json
from datetime import datetime

from fastapi import FastAPI, Response

from app.db import Database
from app.entries.service import ZONE
from app.export import service


def register_export_routes(app: FastAPI, database: Database) -> None:
    @app.get("/api/v1/export")
    def export() -> Response:
        now = datetime.now(ZONE)
        with database.session() as db:
            # One snapshot for every table; the database refuses any write in it.
            db.connection(
                execution_options={
                    "isolation_level": "REPEATABLE READ",
                    "postgresql_readonly": True,
                }
            )
            document = service.build(db, now)
        # The whole file is built before any of it is sent: a failure sends an error.
        body = json.dumps(document, ensure_ascii=False, allow_nan=False, indent=2)
        name = f"recomp-export-{now.date()}.json"
        return Response(
            body.encode(),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )
