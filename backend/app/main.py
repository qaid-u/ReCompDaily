from fastapi import FastAPI

# API docs are off: only deliberately public routes may be reachable without a session.
app = FastAPI(title="ReComp API", docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Public liveness check. Returns no data and does not touch the database."""
    return {"status": "ok"}
