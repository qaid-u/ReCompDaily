from fastapi import FastAPI

from app.auth.gate import AccessGate
from app.auth.routes import register_auth_routes
from app.config import Settings, get_settings
from app.db import Database
from app.errors import install_error_handlers


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    database = Database(settings)
    # API docs are off: only deliberately public routes may be reachable without a session.
    app = FastAPI(
        title="ReComp API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
    )
    install_error_handlers(app)

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        """Public liveness check. Returns no data and does not touch the database."""
        return {"status": "ok"}

    register_auth_routes(app, settings, database)

    # Added last, so it is outermost and runs before anything else.
    app.add_middleware(AccessGate, settings=settings, database=database)
    return app


app = create_app()
