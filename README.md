# ReComp

Personal food-logging PWA. So far you can set daily targets, mark a day as gym or rest, type in meals, see, edit, repeat, rate and remove them, look back at past days, log your weight, follow your streak, level and badges, and download your records. A text description can be turned into a draft by Gemini (local use only, see `.env.example`); photo estimates are not built yet. **It has no sign-in: run it only on your own computer, with fake data** (see [No sign-in](#no-sign-in)). Use fake data only until the terms checks in [docs/TASKS.md](docs/TASKS.md) (T-01) pass.

## Architecture
One repository, one Vercel project, one address. A React PWA is served at `/` and a FastAPI app at `/api/v1`, both from [vercel.json](vercel.json) as two services. Only the backend talks to the database, and only the backend will call an AI provider.

```
Phone / browser (React PWA)
   |  same origin, JSON over HTTPS
   v
FastAPI  /api/v1   (RequestGuard: exact Origin on writes, no-store)
   |  SQLAlchemy 2, Alembic migrations
   v
Supabase Postgres (Singapore, used only as Postgres, Data API off)

AI provider: not connected yet; will sit behind backend/app/ai (fake provider only for now)
```

**Frontend** (`frontend/src`): React, Vite, TypeScript and Tailwind, with a service worker from vite-plugin-pwa that caches static files only, never `/api`. Screens are hash routes: Today, History (day and month view), Add and Edit meal, Weight, Progress, Settings (targets, export, animations). Animated controls are Sakuga VFX web components with plain native fallbacks.

**Backend** (`backend/app`): a modular monolith, one folder per area, each with routes, service and models:

| Module | Does |
|---|---|
| `targets` | Calorie and macro targets from the approved formula, overrides, gym or rest day type |
| `entries` | Meals and items: log, edit, repeat, rate, remove (kept, not deleted), day totals |
| `weight` | One reading per day and the 7-day average |
| `progress` | Streak, XP, level and badges, worked out from the records |
| `export` | One JSON file of all records |
| `ai` | Provider interface and a fake provider; no real provider yet |

Totals and progress are computed by code from stored items, never stored or taken from an AI. Nutrition values are `numeric`/`Decimal`, never float. Times are stored in UTC and each record's day is its `Asia/Kuala_Lumpur` date.

**Data**: Alembic migrations `0001`-`0008` in `backend/alembic/versions` are the only way the schema changes. Tables are in [docs/DATA-MODEL.md](docs/DATA-MODEL.md). Row level security is on for every table, as a second guard in case the Data API is turned on.

**Not built yet**: sign-in, AI text and photo estimates, saved foods, database dump backups. See [docs/TASKS.md](docs/TASKS.md) and the decisions in [docs/adr](docs/adr).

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

## Animations
The animated controls are [Sakuga VFX](https://github.com/finktheartist/sakuga-vfx) (MIT, commit `c3dabb1`), kept unchanged in `frontend/public/sakuga/` with their licence. Do not edit them; style them with `--sk-*` variables and page layout only. Settings → App turns them off.

## Supabase
The hosted database is Supabase, used only as Postgres ([ADR-0002](docs/adr/0002-database-hosting.md)). Local work and tests can keep using a local PostgreSQL. **Never point `TEST_DATABASE_URL` at Supabase: tests delete rows.** Connecting this app to Supabase has not been tried yet. Do these steps yourself, and never paste the database password into a chat or commit it.

1. In your ReComp project, turn off **Enable Data API** (Integrations, then Data API) before creating any tables.
2. Under **Connect**, copy two connection strings and add `?sslmode=require` to each. The **transaction pooler** (port 6543) is for the running app. The **session pooler** (port 5432) is for migrations and `pg_dump`. Percent-encode special characters in the password.
3. Run migrations from a terminal with `DATABASE_URL` set to the session pooler string. A terminal value takes priority over `.env`:

```powershell
uv run --directory backend alembic upgrade head
```

4. In the app's environment, set `DATABASE_URL` to the transaction pooler string.

Free projects are paused after 7 days of low activity and have no backups to download. A setting cannot turn this off on the Free plan, so [keep-supabase-awake.yml](.github/workflows/keep-supabase-awake.yml) runs `select 1` every Monday and Thursday. To enable it, do this yourself and never paste the password into a chat: in GitHub, open Settings → Secrets and variables → Actions and add the repository secret `SUPABASE_KEEPALIVE_URL` (the transaction pooler string, with `?sslmode=require`). GitHub only runs schedules from the default branch (`main`), so merge the file there, then run it once from the Actions tab to check. It stays green only while the secret is valid, so if you change the database password, update the secret. A project that has already paused still has to be resumed from the dashboard.

## Private deployment
The app is deployed to the Vercel project `recompdaily`: https://recompdaily.vercel.app. **Every address asks for your Vercel login** (Settings → Deployment Protection → Vercel Authentication → All Deployments). That is the only thing keeping others out, so never turn it off, and don't create shareable links or bypass secrets. Use fake data only. Saves work only from that exact address (`APP_ORIGIN`).

Until the database is connected, screens that load data show "Could not load". Do these steps yourself, and never paste the database password into a chat:

1. In Supabase, turn the Data API off, then copy both pooler strings (see [Supabase](#supabase)), each with `?sslmode=require`.
2. In a terminal in the project folder, create the tables with the **session pooler** string (port 5432):

```powershell
$env:DATABASE_URL = Read-Host "Session pooler string"
```

```powershell
uv run --directory backend alembic upgrade head
```

```powershell
Remove-Item Env:DATABASE_URL
```

3. In Vercel, open `recompdaily` → Settings → Environment Variables. Add `DATABASE_URL` for Production with the **transaction pooler** string (port 6543), marked Sensitive.
4. Apply it with a new deployment:

```powershell
vercel redeploy https://recompdaily.vercel.app --scope qaid-uqail
```

**Releasing a new version** is manual: the project is not linked to GitHub. Run any new migration first (step 2). Deploy a clean copy of a commit so that no local file is uploaded; `.vercelignore` is a second guard.

## Your copy of the records
**Settings → Prepare export** makes one JSON file: every meal and item (removed ones too), the target history and the day types. It is not encrypted, so keep it private. The app cannot import or restore it, so it is not a database backup. Encrypted database dumps and a restore test are not set up yet (task B-01 in [docs/TASKS.md](docs/TASKS.md)) and are needed before real data.

## No sign-in
Sign-in was removed on 2026-11-26 while the rest of the app is built. **Anyone who can reach the app can use all of it**, which will include reading and changing your records and using your AI quota. Until sign-in returns:

- Deploy only as described under [Private deployment](#private-deployment), and do not expose the dev servers to your network or through a tunnel (for example, no `--host`).
- Use fake data only.

Writes are still refused unless they come from `APP_ORIGIN`, so another website open in your browser cannot make them. This is not access control: any program can send that header. Open the app at the exact `APP_ORIGIN` address (`localhost`, not `127.0.0.1`).

The database still has the unused `owner` and `auth_session` tables from sign-in; migrations create them.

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
| `APP_TZ` | App time zone; only the default is accepted. Not `TZ`, which a host may reserve (unverified) | `Asia/Kuala_Lumpur` |
| `DATABASE_URL` | `postgresql://...` connection string | migrations fail |
| `AI_PROVIDER` | Only `fake` so far; refused in production | `fake` |
| `AI_PROVIDER_KEY` | AI key, server only. Never use a `VITE_` prefix | none |
| `AI_MODEL` | Model name | empty |
| `AI_DAILY_CALL_LIMIT` | Daily AI calls, counted in the database; 0 disables | 0 |
| `APP_ORIGIN` | Browser address of the app; writes must come from it | writes refused |
| `TEST_DATABASE_URL` | Tests only, read from the terminal, not `.env` | database tests fail |

## Layout
`frontend/` (React, Vite), `backend/` (FastAPI, Alembic), `docs/` (requirements, data model, decisions, tasks), `vercel.json` (deployment). More in [Architecture](#architecture).
