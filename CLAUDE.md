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
Read `backend/CLAUDE.md` before running them — a host Postgres can shadow the Docker one. A single backend
test: `pytest tests/test_aurora_scorer.py::test_name` (or `-k <expr>`). Frontend tests
run in CI as `npm test -- --watchAll=false` (from `frontend/`; one file: `npm test -- --watchAll=false App.test.js`); Jest config lives in `package.json` (CSS is mapped to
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
keep them backward-compatible). Secrets (`DB_PASSWORD`, `JWT_SECRET_KEY`, Claude/Stripe keys and the webhook
secret) live only in `/opt/aurora-finder/.env` on the server (mode 600; CD never touches it). Changing it needs
`docker compose -f docker-compose.prod.yml up -d --no-build` in `/opt/aurora-finder` to take effect. Never print
or paste these values into chat/logs — write them straight to the file. `REACT_APP_*` URLs are baked in at
image build (compose build args).

### Host nginx (shared with other projects)

The host's nginx is another project's container (`fashion_insight_nginx`, config
`/home/fashion-insight-app/nginx.conf`) and terminates TLS for `aurorafinder.live`. Aurora's blocks live in
`deploy/host-nginx-aurora-{80,443}.conf` (between `BEGIN/END aurorafinder.live` markers) and are applied by
hand, not by CD; the repo copy is the source of truth. It proxies to the web container on the docker0 gateway
(`172.17.0.1:8090`), which is not publicly exposed. When editing:

- Back up the file, edit **in place** (same inode — it is a single-file bind mount, so `mv`/`sed -i` leaves the
  container on the old copy), run `docker exec fashion_insight_nginx nginx -t`, then reload; roll back on failure.
- Touch only the Aurora region; then check `magicmirror.live` and `api.magicmirror.live` still return 200.
- Certs: `certbot` with the `webroot` method (`/var/www/certbot`) and a reload deploy-hook. The other domains'
  `standalone` renewals will likely fail while nginx holds port 80 (expire 2026-12-15) — not ours to fix silently.

### Admin UI, Stripe

- `/admin` is enabled in prod. Create admins with `docker exec -it aurora-finder-backend-1 python -m
  app.modules.admin.cli create-user <name>` (hidden password prompt, needs a real TTY, min 12 chars).
  The login form is rate-limited in host nginx (`auth_limit` zone) and admin pages send `X-Frame-Options: DENY`.
  Don't rely on `ADMIN_ALLOWED_IPS`: prod runs uvicorn with `--proxy-headers --forwarded-allow-ips='*'`, so the
  client IP comes from a client-suppliable `X-Forwarded-For` and can be spoofed — restrict by IP in nginx instead.
- Stripe is **live** as of 2026-10-05 — a restricted key (`rk_live_`, scoped to `Checkout Sessions: Write`
  only) on an account **shared with the magicmirror/Fashion Insight project** (same account, separate live
  Products; Aurora's three one-time prices — day/3-day/week — live under the `AuroraInt Pass` product). Aurora
  has its own live webhook endpoint (`aurora-finder-billing-webhook`, `/api/billing/webhook`, events
  `checkout.session.completed` and `checkout.session.async_payment_succeeded`) with its own signing secret.
  Local dev still runs on test-mode keys; the webhook secret from `stripe listen` is local-only and won't
  validate in prod.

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

The tick is for the default location only. Viewers can pick another place (or use their browser location)
through `GET /api/dashboard/at`, which builds a snapshot on request instead — see `dashboard` in
`backend/app/modules/CLAUDE.md`. History, the AI adjustment and the WebSocket stay default-location-only.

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

Rovaniemi, Finland (`DEFAULT_LAT`/`DEFAULT_LON`/`DEFAULT_CITY`) is the default: it's what the tick computes,
what the WebSocket pushes and what history records. A viewer can switch to one of the regional map's
curated Finnish places, or to their browser location, via `/api/dashboard/at`. Don't extend that into
per-viewer WebSocket subscriptions or per-location history without asking — the tick is deliberately global.
