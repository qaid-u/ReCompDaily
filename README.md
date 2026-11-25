# ReComp

Personal food-logging PWA. This is a scaffold: it has no business features yet. Use fake data only until the terms checks in [docs/TASKS.md](docs/TASKS.md) (T-01) pass.

## Prerequisites
- Node.js 24 and npm
- [uv](https://docs.astral.sh/uv/) (tested with 0.7.13) and Python 3.12
- PostgreSQL 17

## Setup
Commands are PowerShell, run from the repository root.

```powershell
Copy-Item .env.example .env
```

Create an empty database, then set `DATABASE_URL` in `.env` to match it.

```powershell
npm --prefix frontend ci
```

```powershell
uv sync --directory backend --locked
```

```powershell
uv run --directory backend alembic upgrade head
```

## Run
Backend, at http://127.0.0.1:8000/api/v1/health:

```powershell
uv run --directory backend uvicorn app.main:app --reload
```

Frontend, in a second terminal, at http://localhost:5173 (it proxies `/api` to the backend):

```powershell
npm --prefix frontend run dev
```

The service worker is only built for production. To try it:

```powershell
npm --prefix frontend run build
```

```powershell
npm --prefix frontend run preview
```

`preview` is at http://localhost:4173 and also proxies `/api` to a running backend. Service worker registration failed in the Claude desktop app's built-in browser but worked in headless Chrome. Installing on a phone needs HTTPS, which comes with deployment.

## Test and check
See the Commands section of [AGENTS.md](AGENTS.md). Quick tests:

```powershell
npm --prefix frontend test
```

```powershell
uv run --directory backend pytest
```

## Environment variables
The backend reads `.env` in the repository root; real environment variables take priority.

| Name | Meaning | If unset |
|---|---|---|
| `APP_ENV` | `development`, `test` or `production` | `production` |
| `APP_TZ` | App time zone. Not `TZ`, which a host may reserve (unverified) | `Asia/Kuala_Lumpur` |
| `DATABASE_URL` | `postgresql://...` connection string | migrations fail |
| `AI_PROVIDER` | Only `fake` so far; refused in production | `fake` |
| `AI_PROVIDER_KEY` | AI key, server only. Never use a `VITE_` prefix | none |
| `AI_MODEL` | Model name | empty |
| `AI_DAILY_CALL_LIMIT` | Daily AI calls; 0 disables. Not enforced until T-09 | 0 |
| `OWNER_GOOGLE_SUB` | The one allowed Google account ID (T-02) | not read yet |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in (T-02) | not read yet |
| `SESSION_SECRET` | Cookie signing secret (T-02) | not read yet |

## Layout
`frontend/` (React, Vite), `backend/` (FastAPI, Alembic), `docs/` (requirements, data model, decisions, tasks).
