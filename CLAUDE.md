# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

AuroraInt — a real-time aurora-borealis dashboard for Rovaniemi, Finland. A FastAPI backend
polls space-weather/weather/astronomy sources on a fixed interval ("tick"), computes an aurora
visibility score, persists history, and pushes snapshots to a React frontend over WebSocket.

## Commands

Local dev runs entirely through Docker Compose (`Makefile` wraps it):

```
make dev      # docker compose up -d --build — postgres, backend (hot-reload), frontend (hot-reload)
make logs     # tail all services
make ps       # container status
make migrate  # run alembic migrations manually (also runs automatically on backend boot)
make health   # curl backend /api/health and frontend root
make down     # stop the stack
```

Backend: http://localhost:8000 · Frontend: http://localhost:3000 · Postgres: localhost:5432

Backend tests (run outside Docker, using the local venv):

```
cd backend
source venv/bin/activate
pytest                          # all tests
pytest tests/test_aurora_scorer.py            # single file
pytest tests/test_aurora_scorer.py::TestTiered::test_returns_default_when_none  # single test
```

Some tests (e.g. `test_history_repository.py`) hit a real Postgres using the `DB_*` env vars, with
migrations applied first. Locally, `make dev` provides that DB on `localhost:5432`; CI
(`.github/workflows/ci.yml`) uses a `postgres:16` service, runs `alembic upgrade head`, then `pytest`.
**Gotcha:** a Homebrew Postgres may also listen on host `localhost:5432` and shadow the Docker one, so
host-run `pytest`/`alembic` can silently hit that separate database (check with
`select inet_server_addr(), version()`); migrations for the Docker DB run in the container on boot, and the
image must be rebuilt (`docker compose up -d --build backend`) to pick up new migration files — only `app/` is mounted.
There is no `conftest.py`/`pytest.ini`; async tests opt in with `pytestmark = pytest.mark.asyncio`.

Frontend (inside `frontend/`):

```
npm start   # dev server (usually via docker compose instead)
npm test    # CRA/jest test runner (CI runs: npm test -- --watchAll=false)
npm run build
```

Jest config lives in `package.json` (CSS is mapped to `src/__mocks__/styleMock.js`; `react-leaflet`
is whitelisted in `transformIgnorePatterns` because it ships ESM). CI also runs `npm run build` and
builds both Docker images. There is no separate lint script — ESLint runs via CRA's `react-app` config.

Migrations (`backend/alembic/`):

```
docker compose exec backend alembic revision --autogenerate -m "message"
docker compose exec backend alembic upgrade head
```

`alembic.ini` deliberately leaves `sqlalchemy.url` unset — `alembic/env.py` reads the connection
string from `app.core.config.settings.database_url` at runtime, so there's one source of truth
for DB credentials.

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

The same tick also computes the regional aurora map and its forecast (see `regional_aurora` below)
and writes them to their own caches (`regional_cache`, `regional_forecast_cache`); those are served
by plain REST endpoints, not the WebSocket. The scheduler is a bare asyncio loop
(`app/core/scheduler.py`) — a failed tick is logged and the loop continues.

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

### Backend module layout (`backend/app/modules/`)

Each module is self-contained: `client.py` (external API calls), `service.py` (orchestration/business
logic), `schemas.py` (pydantic models), `router.py` (FastAPI routes) where applicable.

- `dashboard` — the shared schema + `GET /api/dashboard/latest` + `WS /ws/dashboard`
- `space_weather` — NOAA-sourced Kp index, solar wind, X-ray flux, flare forecasts
- `weather` — FMI primary / Open-Meteo fallback (`Weather.source` tells you which answered)
- `astronomy` — pure-math moon phase, sun elevation, twilight, magnetic midnight, dark-sky visibility
- `aurora` — the canonical score: `score = base_score + ai_adjustment` (clamped 0-100).
  `base_score` is a deterministic heuristic (kp + solar wind + cloud cover) and is **always**
  authoritative; `ai_adjustment` is a bounded `[-10, 10]` Claude-based nudge that defaults to 0
  if the AI call is unavailable, fails, or times out. Never let AI unavailability break scoring.
- `regional_aurora` — per-location "site score" for many places across Finland (the map page),
  as opposed to `aurora`, which scores the single fixed location. Fuses NOAA OVATION oval
  probability, cloud-cover forecast in tonight's viewing window, and light pollution. Entirely
  deterministic (no AI) and intentionally does **not** reuse `aurora/scorer.py`. Places and light-pollution
  values are static committed JSON in `regional_aurora/data/`, generated by one-time scripts in
  `backend/scripts/` (`build_regional_places.py`, `build_light_pollution.py` — the latter needs a
  local-only `pip install rasterio`, deliberately not in `requirements.txt`). `GET /api/regional-aurora/latest`
  is public; `/forecast` requires an entitlement.
- `vision` — webcam fetching + AI-based aurora detection in webcam images
- `ai_chat` — server-side proxy to Claude for the dashboard chat feature (`POST /api/ai/chat`)
- `history` — Postgres persistence: `snapshots` (one row/tick, raw `JSONB` + flattened columns
  for forward-compat), `snapshots_hourly` (AVG-aggregated rollups; raw rows older than
  `HISTORY_RAW_RETENTION_DAYS` get pruned after rollup), `webcam_observations`
- `auth` — accounts + entitlements (JWT sessions, bcrypt password hashing). Tier is always
  re-derived from `entitlements` at request time via `get_current_tier`/`get_current_tier_ws`,
  never cached in the JWT — a short pass must stop being "premium" before the 30-day login
  session expires. `require_entitlement` gates whole endpoints (e.g. `/api/history/range`);
  the dashboard snapshot instead trims specific fields per-tier (see `dashboard/service.py`).
  The real access token is never put in a URL: the WebSocket connect query param instead
  carries a 60s single-purpose `ws_ticket` minted via `POST /api/auth/ws-ticket` (an
  authenticated REST call, so the real token only ever travels as an `Authorization` header).
- `billing` — Stripe Checkout (one-time day/week/month passes, not subscriptions) + webhook.
  The webhook (`checkout.session.completed`) is the only place an entitlement is ever created —
  never trust a client-side success redirect. `session-status` mints the post-checkout
  password-setup token once the webhook has landed (polled by the frontend to cover the race),
  but only for the browser that started checkout: `POST /checkout` sets an HttpOnly nonce
  cookie and passes the same nonce to Stripe as `client_reference_id`; `session-status`
  requires the cookie to match before minting anything, since the `session_id` in the
  redirect URL is not itself a secret (browser history, referer headers, proxy logs).
- `embed` + `admin` — company tier. An admin grants a company (account_type `company`) a bulk
  `plan="company"`, `source="admin_grant"` entitlement plus an `embed_keys` row (SHA-256-hashed key
  shown once, domain allowlist, `revoked_at`); key validity follows the linked entitlement. The
  iframe target `GET /embed/widget?key=&widget=score|forecast|weather` is server-rendered HTML (no React) so it can send a per-key
  `frame-ancestors` CSP — that CSP is the domain enforcement. It never falls back to the fixture
  snapshot. Provision via `POST /api/admin/company-grants` (header `X-Admin-Key`; `ADMIN_API_KEY`
  unset = routes 404) or `docker compose exec backend python -m app.modules.embed.cli --email ...
  --months N --domain example.com` (`--revoke KEY_ID` to disable). The same `require_admin` gate also serves comped premium:
  `POST /api/admin/premium-grants` (email + `expires_at`, optional `starts_at`; `plan="comped"`) returns a
  `signup_url` (`/create-password#token=…`, fragment-borne) while the account has no password, and
  `POST /api/admin/entitlements/{id}/end` ends any `admin_grant` entitlement (Stripe purchases are refused).
  **Admin UI** (`/admin`, `admin/ui.py` + `admin/templates/`): server-rendered Jinja2, no JavaScript, its own
  `admin_users` table (bcrypt; created only via `python -m app.modules.admin.cli create-user <name>`, never a
  web signup). HttpOnly + `SameSite=Strict` cookie holding an `admin_session` JWT with a per-session CSRF
  token that every POST must echo; the admin row is re-checked each request so disabling one cuts them off
  immediately. Off unless `ADMIN_UI_ENABLED=true` (all routes 404), optional `ADMIN_ALLOWED_IPS`, in-memory
  login throttle. Secrets (embed keys, signup links) are shown once on the result page. Forms are parsed by
  hand (`ui_auth.read_form`) to avoid a python-multipart dependency.
- `licensing` — superseded by `auth`/`billing` above (see its README); kept empty, not deleted,
  purely as a pointer. No other module imports it.

`app/core/` holds cross-cutting infra with no module dependencies: `config.py` (pydantic-settings,
env-driven), `db.py` (async SQLAlchemy engine/session), `cache.py` (in-memory latest-snapshot
cache), `scheduler.py` (the tick timer), `websocket_manager.py` (broadcast to connected clients),
`ai_client.py` (shared `anthropic.AsyncAnthropic` client — returns `None` if `CLAUDE_API_KEY`
isn't set; callers must treat that as expected and degrade gracefully, never raise).

### Frontend structure (`frontend/src/`)

- `hooks/useDashboardSocket.js` — owns the WebSocket connection to `/ws/dashboard`, the primary
  live-data source for the dashboard
- `hooks/useHistory.js` — fetches `/api/history/range` for historical views;
  `useRegionalAurora.js` / `useRegionalAuroraForecast.js` — the map's REST data
- `context/AuthContext.js` — token + `tier`, consumed by `App.js` and passed down as props; the core
  dashboard is public, and only individual premium widgets are gated (`<Gated>`)
- `App.js` — desktop (`md+`) renders `DesktopDashboard` (all sections at once); mobile renders one page
  at a time via `MobileBottomNav` state. Pages/widgets receive the snapshot as props — nothing fetches
  on its own except the history/regional hooks. A shared map link uses `?view=map&offset=N`.
- `services/apiClient.js` / `services/websocketClient.js` — HTTP/WS transport
- `components/pages/` — one component per dashboard section (Aurora, Weather, Webcams, Satellite,
  Cloud/Moon, Historical, AI Assistant) plus `DesktopDashboard.jsx` as the composed layout
- `components/ui/` — presentational widgets (score gauges, badges, charts) consumed by the pages
- Styling is Tailwind (`tailwind.config.js`); `REACT_APP_API_URL`/`REACT_APP_WS_URL` (browser-facing,
  so `localhost` even inside Docker — the browser runs on the host, not the docker network) select
  the backend.

### Config and secrets

All runtime config is env-driven through `app/core/config.py` (`Settings`, pydantic-settings) —
see `backend/.env.example` for the full var list. `CLAUDE_API_KEY` is server-side only; never
prefix an AI-related var with `REACT_APP_` or otherwise expose it to the frontend bundle.
`docker-compose.yml` documents defaults inline and notes the DB_HOST distinction: `postgres`
(the compose service name) for backend-to-DB traffic, `localhost` for anything the browser
resolves.

### Default location

Single fixed location for v1: Rovaniemi, Finland (`DEFAULT_LAT`/`DEFAULT_LON`/`DEFAULT_CITY`).
Multi-location support is explicitly out of scope until a future phase — don't build toward it
speculatively.
