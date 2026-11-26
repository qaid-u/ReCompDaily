# ReComp

Personal food-logging PWA. So far it has owner sign-in only; no food features yet. Use fake data only until the terms checks in [docs/TASKS.md](docs/TASKS.md) (T-01) pass.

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

## Supabase
The hosted database is Supabase, used only as Postgres ([ADR-0002](docs/adr/0002-database-hosting.md)). Local work and tests can keep using a local PostgreSQL. **Never point `TEST_DATABASE_URL` at Supabase: tests delete rows.** Connecting this app to Supabase has not been tried yet. Do these steps yourself, and never paste the database password into a chat or commit it.

1. In your ReComp project, turn off **Enable Data API** (Integrations, then Data API) before creating any tables.
2. Under **Connect**, copy two connection strings and add `?sslmode=require` to each. The **transaction pooler** (port 6543) is for the running app. The **session pooler** (port 5432) is for migrations, the owner commands and `pg_dump`. Percent-encode special characters in the password.
3. Run migrations from a terminal with `DATABASE_URL` set to the session pooler string. A terminal value takes priority over `.env`:

```powershell
uv run --directory backend alembic upgrade head
```

4. In the app's environment, set `DATABASE_URL` to the transaction pooler string.

Free projects may be paused after 7 days of low activity and have no backups to download.

## Google sign-in
Do these steps yourself, and never paste the client secret into a chat or commit it.

1. In Google Cloud, create an OAuth client of type **Web application**.
2. Add these authorised redirect URIs: `http://localhost:5173/api/v1/auth/callback` (the app) and `http://127.0.0.1:8765/callback` (the account ID helper).
3. In `.env`, set `APP_ORIGIN`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and a new `SESSION_SECRET`. This prints a suitable secret:

```powershell
uv run --directory backend python -c "import secrets; print(secrets.token_urlsafe(48))"
```

4. Find your Google account ID. Open the address it prints; it creates no session and stores nothing:

```powershell
uv run --directory backend python -m app.auth.cli show-google-id
```

5. Put that ID in `.env` as `OWNER_GOOGLE_SUB`, then create the owner:

```powershell
uv run --directory backend python -m app.auth.cli create-owner
```

Open the app at the exact `APP_ORIGIN` address (`localhost`, not `127.0.0.1`), or writes are refused. To sign out every device:

```powershell
uv run --directory backend python -m app.auth.cli revoke-all
```

For a deployed app, set `APP_ORIGIN` to its https address and add `<that address>/api/v1/auth/callback` as a redirect URI. This has not been tried yet.

## Test and check
See the Commands section of [AGENTS.md](AGENTS.md). Backend tests need an empty, disposable Postgres database whose name ends in `_test`. **They delete the rows in it.** Create one, then set its address in the same terminal:

```powershell
$env:TEST_DATABASE_URL = "postgresql://recomp:change-me@localhost:5432/recomp_test"
```

Quick tests:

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
| `APP_ORIGIN` | Browser address of the app; writes must come from it | writes and sign-in refused |
| `OWNER_GOOGLE_SUB` | Account ID used by `create-owner`; sign-in then checks the database | `create-owner` fails |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in | sign-in off |
| `SESSION_SECRET` | Signs the 10-minute sign-in cookie; 32+ characters | sign-in off |
| `TEST_DATABASE_URL` | Tests only, read from the terminal, not `.env` | database tests fail |

## Layout
`frontend/` (React, Vite), `backend/` (FastAPI, Alembic), `docs/` (requirements, data model, decisions, tasks).
