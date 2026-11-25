import httpx2
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app.auth.gate import AccessGate
from app.auth.google import build_google_client
from app.auth.routes import register_auth_routes
from app.config import Settings, get_settings
from app.db import Database
from app.errors import install_error_handlers


def create_app(
    settings: Settings | None = None,
    google_transport: httpx2.AsyncBaseTransport | None = None,
) -> FastAPI:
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

    google = None
    if settings.sign_in_configured and settings.session_secret:
        google = build_google_client(settings, google_transport)
        # Short-lived signed cookie for state, nonce and the PKCE verifier during sign-in.
        # It never holds the signed-in session.
        app.add_middleware(
            SessionMiddleware,
            secret_key=settings.session_secret.get_secret_value(),
            session_cookie="recomp_oauth",
            max_age=600,
            path="/api/v1/auth",
            same_site="lax",
            https_only=settings.secure_cookies,
        )
    register_auth_routes(app, settings, database, google)

    # Added last, so it is outermost and runs before anything else.
    app.add_middleware(AccessGate, settings=settings, database=database)
    return app


app = create_app()
