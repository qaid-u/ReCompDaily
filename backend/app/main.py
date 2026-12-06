from fastapi import FastAPI

from app.ai.routes import register_ai_routes, register_ai_usage_route
from app.ai.usage import DbMeter
from app.config import Settings, get_settings
from app.db import Database
from app.entries.routes import register_entry_routes
from app.errors import install_error_handlers
from app.export.routes import register_export_routes
from app.guard import RequestGuard
from app.progress.routes import register_progress_routes
from app.saved_foods.routes import register_saved_food_routes
from app.targets.routes import register_target_routes
from app.weight.routes import register_weight_routes


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    database = Database(settings)
    # There is no sign-in, so every route is open to anyone who can reach the app.
    # API docs stay off: they are not part of the app.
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
        """Liveness check. Returns no data and does not touch the database."""
        return {"status": "ok"}

    register_target_routes(app, settings, database)
    register_entry_routes(app, database)
    register_export_routes(app, database)
    register_saved_food_routes(app, database)
    register_progress_routes(app, database)
    register_weight_routes(app, database)
    register_ai_routes(app, settings, DbMeter(database))
    register_ai_usage_route(app, settings, database)

    # Added last, so it is outermost and runs before anything else.
    app.add_middleware(RequestGuard, settings=settings)
    return app


app = create_app()
