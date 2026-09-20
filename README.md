# Aurora Finder

A real-time aurora-borealis dashboard for Rovaniemi, Finland — live at **https://aurorafinder.live**.

A FastAPI backend polls space-weather, weather and astronomy sources every ~50 seconds, computes an aurora
visibility score, stores history, and pushes each snapshot to a React frontend over WebSocket. Viewers can also
switch to other Finnish places or their browser location.

## Features

- **Live dashboard** — Kp index and forecast, solar wind, X-ray flux, weather and cloud cover, moon/sun times,
  light pollution, and an aurora score with a "why" breakdown.
- **Aurora score** — a deterministic heuristic (Kp + solar wind + cloud cover) plus a bounded AI nudge
  (`±10`). The AI part is optional: with no `CLAUDE_API_KEY`, or if the call fails, the score is just the heuristic.
- **Regional map** — per-place viewing scores across Finland, with tonight's forecast.
- **Location picker** — curated Finnish places or "Use my location".
- **History, webcams, AI chat** — historical charts, webcam observations, and a Claude-backed chat (free tier is
  metered; pass holders are unlimited).
- **Access tiers** — the core dashboard is public; a few widgets are premium. Premium is sold as one-time
  day / 3-day / week passes through Stripe Checkout.
- **Company embed and admin UI** — embeddable widget for companies, and a server-rendered `/admin`.

## Stack

| Part | Tech |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy + Alembic, PostgreSQL 16 |
| Frontend | React 19 (Create React App), Tailwind, Recharts, Leaflet |
| Integrations | NOAA SWPC, FMI / Open-Meteo, Anthropic Claude, Stripe |
| Infra | Docker Compose, GitHub Actions CI/CD, Hetzner host behind nginx |

## Getting started

Requires Docker with Compose.

```bash
cp backend/.env.example backend/.env      # then fill in values (see below)
cp frontend/.env.example frontend/.env
make dev                                   # postgres + backend + frontend, hot-reload
make health                                # check the API and frontend respond
```

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend | http://localhost:8000 |
| Postgres | localhost:5432 |

Migrations run automatically when the backend container starts; `make migrate` runs them by hand.

Other targets: `make logs`, `make ps`, `make down`, `make build`. To test Stripe checkout locally, log in with
`stripe login` once and run `make stripe-listen` in its own terminal — without it, payments complete on
Stripe's side but no entitlement is created locally.

### Configuration

All backend config is environment-driven; `backend/.env.example` lists every variable with comments. The ones you
are most likely to touch:

- `DB_*` — database connection (`postgres` as host from inside Compose, `localhost` from the host).
- `CLAUDE_API_KEY` — optional; enables the AI score adjustment and chat.
- `JWT_SECRET_KEY`, `STRIPE_*` — auth and billing.
- `DEFAULT_LAT` / `DEFAULT_LON` / `DEFAULT_CITY` — the default location (Rovaniemi).
- `ADMIN_UI_ENABLED` — turns on `/admin`.

`CLAUDE_API_KEY` and other secrets are server-side only — never expose them through a `REACT_APP_*` variable.
Frontend URLs (`REACT_APP_API_URL`, `REACT_APP_WS_URL`) are browser-facing, so they use `localhost`.

## Tests

```bash
# Backend — from the host, using the local venv
cd backend && source venv/bin/activate && pytest
pytest tests/test_aurora_scorer.py            # one file

# Frontend
cd frontend && npm test -- --watchAll=false
```

Some backend tests need Postgres with migrations applied. A Homebrew Postgres on `localhost:5432` can shadow the
Docker one — see [`backend/CLAUDE.md`](backend/CLAUDE.md). CI (`.github/workflows/ci.yml`) runs both suites, then
builds the frontend and both Docker images.

## Project layout

```
backend/app/
  main.py              app + lifespan (starts the scheduler)
  scheduler_job.py     run_tick(): fetch → score → cache → persist → broadcast
  core/                config, cache, scheduler, websocket manager, AI client
  modules/             weather, space_weather, astronomy, aurora, regional_aurora,
                       dashboard, history, ai_chat, auth, billing, embed, admin, ...
backend/alembic/       database migrations
frontend/src/          App.js, components/{pages,ui}, hooks/, context/
deploy/                production deploy script and host nginx config
docs/AGENT_CONTRACTS.md  the DashboardSnapshot payload contract
```

`DashboardSnapshot` (`backend/app/modules/dashboard/schemas.py`) is the single shared contract between backend
modules and the frontend; [`docs/AGENT_CONTRACTS.md`](docs/AGENT_CONTRACTS.md) explains it.

## API at a glance

- `GET /api/dashboard/latest` — cached snapshot for the default location (503 before the first tick)
- `GET /api/dashboard/at?place=<id>` or `?lat=&lon=` — snapshot for a chosen location
- `WS /ws/dashboard` — cached snapshot on connect, then one message per tick
- `GET /api/places`, `GET /api/history/range`, `POST /api/ai/chat`, `GET /api/health`

## Deployment

Every push to `main` that passes CI is deployed by `.github/workflows/cd.yml`: it builds amd64 images, ships them
over SSH, and `deploy/remote-deploy.sh` recreates the containers, health-checks them, and rolls back the images on
failure. Migrations are not reverted on rollback, so keep them backward-compatible. Production secrets live only
in `/opt/aurora-finder/.env` on the server.

More detail for contributors and coding agents is in [`CLAUDE.md`](CLAUDE.md).
