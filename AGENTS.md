# AGENTS.md

Guidance for coding agents working on ReComp, a single-owner food-logging PWA.

## Read first
- `docs/PRD-lite.md`: requirements (§3), acceptance criteria (§4), architecture (§7), threats (§8), screens (§10, proposed)
- `docs/DATA-MODEL.md`: approved schema
- `docs/TASKS.md`: task order and Definition of Done
- `docs/adr/`: decisions

## Rules
- Work on one task from `docs/TASKS.md`; add nothing outside accepted scope (PRD §6).
- `[CONFIRM]` marks an undecided value or rule. Ask; don't treat it as approved.
- Propose new dependencies (purpose and licence) and wait for approval.
- Modular monolith; no empty placeholder folders. Only the backend calls AI.
- Totals are computed by code. Use `numeric` / `Decimal` for nutrition values, never float.
- There is no sign-in (removed 2026-11-26 by owner decision, to be restored later). Every route is open, so: fake data only. Run it locally, or deploy only to the Vercel project `recompdaily`, which must keep Vercel Authentication on **all** deployments (owner, 2026-11-28, replacing "no deployment"). Without asking, never weaken that protection, create a bypass secret or shareable link (`vercel curl` creates one), or deploy elsewhere. Don't add sign-in unasked. Keep `RequestGuard` (`backend/app/guard.py`: exact `Origin` on writes, `no-store`); GET changes nothing. Update the route inventory in `tests/test_access.py` when adding routes.
- Never cache `/api` in the service worker. Never store or log photos.
- No secrets or personal data in code, tests, logs or commits. Tests use `FakeProvider`.
- Fake data only until the T-01 terms checks pass.
- No schema migrations without approval.

## Commands
Run from the repository root.

| Task | Command |
|---|---|
| Install frontend | `npm --prefix frontend ci` |
| Install backend | `uv sync --directory backend --locked` |
| Run frontend | `npm --prefix frontend run dev` |
| Run backend | `uv run --directory backend uvicorn app.main:app --reload` |
| Frontend lint | `npm --prefix frontend run lint` |
| Frontend format / check | `npm --prefix frontend run format` / `npm --prefix frontend run format:check` |
| Frontend type-check | `npm --prefix frontend run typecheck` |
| Frontend test | `npm --prefix frontend test` |
| Frontend build | `npm --prefix frontend run build` |
| Frontend audit | `npm --prefix frontend audit --audit-level=high` |
| Backend lint | `uv run --directory backend ruff check .` |
| Backend format / check | `uv run --directory backend ruff format .` / `uv run --directory backend ruff format --check .` |
| Backend type-check | `uv run --directory backend mypy` |
| Backend test | `uv run --directory backend pytest` (needs `TEST_DATABASE_URL`; database name ends in `_test`; rows are deleted) |
| Backend audit | `uv run --directory backend pip-audit --skip-editable` |
| Migrate | `uv run --directory backend alembic upgrade head` |
| New migration | `uv run --directory backend alembic revision -m "message"` |
