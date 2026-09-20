# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Aurora Finder — a real-time aurora-borealis dashboard for Rovaniemi, Finland. A FastAPI backend
polls space-weather/weather/astronomy sources on a fixed interval ("tick"), computes an aurora
visibility score, persists history, and pushes snapshots to a React frontend over WebSocket.

## Commands

Local dev runs entirely through Docker Compose, wrapped by the `Makefile` (`make dev` starts postgres,
backend and frontend with hot-reload; the other targets, including `make stripe-listen`, are in the
Makefile). Backend :8000, frontend :3000, Postgres :5432.

Backend tests run outside Docker from the local venv: `cd backend && source venv/bin/activate && pytest`.
Read `backend/CLAUDE.md` before running them — a host Postgres can shadow the Docker one. Frontend tests
run in CI as `npm test -- --watchAll=false`; Jest config lives in `package.json` (CSS is mapped to
`src/__mocks__/styleMock.js`; `react-leaflet` is whitelisted in `transformIgnorePatterns` because it ships
ESM). CI also runs `npm run build` and builds both Docker images. There is no separate lint script —
ESLint runs via CRA's `react-app` config.

Run migrations in the container (`docker compose exec backend alembic revision --autogenerate -m "..."`,
`alembic upgrade head`). `alembic.ini` deliberately leaves `sqlalchemy.url` unset — `alembic/env.py` reads
the connection string from `app.core.config.settings.database_url` at runtime, so there's one source of
truth for DB credentials.

## Deployment

Production is https://aurorafinder.live on a shared Hetzner box (`46.62.155.24`), stack in `/opt/aurora-finder`
via `docker-compose.prod.yml` (separate from the dev compose file). `.github/workflows/cd.yml` deploys every
push to `main` once CI passes: builds amd64 images, ships them over SSH, and `deploy/remote-deploy.sh`
recreates containers, health-checks, and rolls the images back on failure (migrations are not reverted, so
keep them backward-compatible). Secrets (`DB_PASSWORD`, `JWT_SECRET_KEY`, Stripe/Claude keys) live only in
`/opt/aurora-finder/.env` on the server. `REACT_APP_*` URLs are baked in at image build (compose build args).
The host's nginx (another project's container) terminates TLS; its Aurora blocks are in
`deploy/host-nginx-aurora-*.conf` and are applied by hand, not by CD — that nginx also serves other sites, so
back up `/home/fashion-insight-app/nginx.conf` and run `nginx -t` before any reload.

## Architecture

### The tick loop is the core mechanism

`app/scheduler_job.py::run_tick()` is the single integration point, invoked on a timer
(`SNAPSHOT_INTERVAL_SECONDS`, default 50s) by `app/core/scheduler.py` from `app/main.py`'s
lifespan. Each tick:

1. Fetches space weather, weather, and webcam observations concurrently (`asyncio.create_task`)
2. Computes astronomy data and the aurora score (astronomy needs the Kp value; aurora needs
   weather + solar wind), then awaits the webcam task
3. Assembles one `DashboardSnapshot`, writes it to the in-memory cache (`app/core/cache.py`),
   persists it via `history/repository.py`, and broadcasts it to all connected WebSocket clients
   (`app/core/websocket_manager.py`)

The same tick also computes the regional aurora map and its forecast (see `regional_aurora` in
`backend/app/modules/CLAUDE.md`) and writes them to their own caches (`regional_cache`,
`regional_forecast_cache`); those are served by plain REST endpoints, not the WebSocket. The scheduler is a
bare asyncio loop — a failed tick is logged and the loop continues.

`GET /api/dashboard/latest` serves the cached snapshot (503 before the first tick runs);
`WS /ws/dashboard` sends the cached snapshot on connect, then one message per tick.

### `DashboardSnapshot` is the one shared contract

Every module builds against `backend/app/modules/dashboard/schemas.py` (pydantic) — this is the
type-checked source of truth for the whole payload shape (space_weather, weather, astronomy,
aurora, webcams, location). `docs/AGENT_CONTRACTS.md` explains and indexes that schema, documents
the module → owner mapping, and lists rules for changing it (edit schemas.py first, then update
the doc, then announce — other modules may be building against the old shape). If the doc and the
code ever disagree, the code wins.

Before the tick loop was wired up, endpoints served `app/modules/dashboard/fixture.py::build_fixture_snapshot()`
— a hardcoded but schema-valid snapshot. It's still useful as a reference for the schema shape and
for frontend work that doesn't need a live backend.

### Where the details live

Per-module backend rules (auth tiers, billing/webhook, company embed + admin UI, regional map) are in
`backend/app/modules/CLAUDE.md`; frontend structure and gating in `frontend/src/CLAUDE.md`. Two rules apply
everywhere:

- **AI never breaks the core path.** The aurora `score = base_score + ai_adjustment`; `base_score` is a
  deterministic heuristic and is always authoritative, and `ai_adjustment` (bounded `[-10, 10]`) defaults to 0
  if the AI call is unavailable, fails, or times out. `app/core/ai_client.py` returns `None` when
  `CLAUDE_API_KEY` isn't set — callers must treat that as expected and degrade gracefully, never raise.
- **`CLAUDE_API_KEY` is server-side only.** Never prefix an AI-related var with `REACT_APP_` or otherwise
  expose it to the frontend bundle.

### Config and secrets

All runtime config is env-driven through `app/core/config.py` (`Settings`, pydantic-settings) —
see `backend/.env.example` for the full var list.
`docker-compose.yml` documents defaults inline and notes the DB_HOST distinction: `postgres`
(the compose service name) for backend-to-DB traffic, `localhost` for anything the browser
resolves.

### Default location

Single fixed location for v1: Rovaniemi, Finland (`DEFAULT_LAT`/`DEFAULT_LON`/`DEFAULT_CITY`).
Multi-location support is explicitly out of scope until a future phase — don't build toward it
speculatively.
