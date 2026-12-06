# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

ReComp is a single-owner food-logging PWA. **[AGENTS.md](AGENTS.md) is authoritative** for rules, the full command table and the read-first docs (`docs/PRD-lite.md`, `docs/DATA-MODEL.md`, `docs/TASKS.md`, `docs/adr/`). Read it before changing anything; the points below are the ones most easily broken.

## Hard constraints
- **No sign-in; every route is open.** Fake data only. Run locally, or deploy only to the Vercel project `recompdaily` with Vercel Authentication kept on for all deployments. Never create bypass secrets or shareable links (`vercel curl` makes one). Don't add sign-in unasked.
- Keep `RequestGuard` (`backend/app/guard.py`): exact `Origin` on writes, `no-store`. GET must not change anything. Adding a route means updating the route inventory in `backend/tests/test_access.py`.
- Never cache `/api` in the service worker; never store or log photos; only the backend calls AI.
- Nutrition values are `numeric`/`Decimal`, never float. Totals and progress are computed by code from stored items, never stored or taken from AI.
- No schema migrations, new dependencies, or work outside one `docs/TASKS.md` task without approval. `[CONFIRM]` in docs means undecided: ask.
- Tests use `FakeProvider`; no secrets or personal data anywhere.

## Commands (repo root, PowerShell)
Full table is in AGENTS.md. Single-test forms:

```powershell
npm --prefix frontend test -- src/path/file.test.ts
```

```powershell
uv run --directory backend pytest backend/tests/test_weight_api.py -k name
```

Backend tests need `TEST_DATABASE_URL` set in the terminal to a disposable Postgres database whose name ends in `_test`; **they delete its rows**. Never point it at Supabase. CI is `.github/workflows/ci.yml`.

## Architecture
- One repo, one Vercel project: `vercel.json` serves the React/Vite PWA at `/` and FastAPI at `/api/v1` as two services. In dev, Vite (5173) proxies `/api` to uvicorn (8000); open the app at `localhost`, not `127.0.0.1`, because writes must match `APP_ORIGIN` exactly.
- Backend (`backend/app`) is a modular monolith: `entries`, `targets`, `weight`, `progress`, `export`, `ai`, each with `routes.py` (`register_*_routes`), `service.py` and `models.py`, wired in `create_app` in `main.py`. Shared pieces: `config.py` (env via `.env` at repo root; real env wins), `db.py`, `errors.py` (problem responses), `amounts.py`. `legacy_tables.py` and the `owner`/`auth_session` tables are leftovers from removed sign-in.
- Meals are removed by marking, not deleting; export includes removed items. Times are stored UTC; a record's day is its `Asia/Kuala_Lumpur` date.
- Schema changes only via Alembic (`backend/alembic/versions`, currently `0001`-`0007`); RLS is on for every table. Schema docs: `docs/DATA-MODEL.md`.
- Frontend (`frontend/src`) mirrors the backend by feature folder (`entries`, `targets`, `weight`, `progress`, `history`, `export`) plus `effects` (animated controls). Screens are hash routes. Animated controls are vendored Sakuga VFX web components in `frontend/public/sakuga/`: do not edit them; style via `--sk-*` variables only, and keep native fallbacks.
- Tooling: frontend uses oxlint, vitest and prettier; backend uses ruff, mypy, pytest and pip-audit.
