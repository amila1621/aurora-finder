# AuroraInt — Handoff

Written 2026-09-16, updated 2026-09-17 after a follow-on session added the regional aurora
map. Read this before doing anything else in this repo — it's the fastest way to get oriented.

## What this is

A full, greenfield redo of `ArcticDashboard` (sibling folder, read-only reference — never
modify it). Core architectural change from the old project: **Python does all data-fetching
and analysis; React is pure visualization.** The old project had scattered, duplicated,
sometimes-broken client-side logic (four disagreeing aurora-score formulas, a webcam
"AI analysis" that was dead code, an AI chat panel that called Anthropic directly from the
browser with no API key and never worked). AuroraInt fixes all of that server-side.

Full rationale and the original architecture plan are at
`~/.claude/plans/staged-discovering-sutherland.md` — read that for the *why* behind every
design choice below if you need it. `docs/AGENT_CONTRACTS.md` is the living contract
(the `DashboardSnapshot` schema, endpoint list, module ownership map) — keep it in sync with
`backend/app/modules/dashboard/schemas.py` if you change the data shape. Note: the regional
aurora map (below) is deliberately **not** part of that contract — it's a separate, additive
endpoint/schema so it doesn't entangle the single-location v1 architecture.

## ⚠️ Nothing has been committed yet — review before touching git history

Still only 2 commits on `main` (same as the original Phase 0/1/2 work). Everything since,
across two sessions, is uncommitted:
- A root `CLAUDE.md` and `.claude/` (from a concurrent `/init` run in the first session).
- ~24 small pre-existing frontend formatting diffs from that same concurrent session —
  never reviewed, still sitting there.
- This session's entire regional-aurora-map feature (new backend module, new frontend
  components, weather-client bug fixes, AI-cost changes) — see below. `git status` shows the
  full list; nothing has been squashed or cleaned up.

Also still true: check `ps aux | grep uvicorn` and `docker compose ps` before starting a new
backend instance. As of this writing, the backend (`uvicorn --reload`, PID varies) and frontend
(`react-scripts start`) are already running **locally, not via Docker** (`docker compose ps`
fails — Docker daemon isn't running on this machine right now) against the same local Postgres
`aurora_int` database. Don't start a second instance without checking first.

## Current status (2 commits on `main`, large uncommitted diff on top)

- `2f4f2d6` — Phase 0: FastAPI + CRA scaffolds, verified booting, `docs/AGENT_CONTRACTS.md` written.
- `b48a3d9` — Phase 1+2: five parallel agents built every module (space_weather, weather,
  astronomy, aurora, vision, ai_chat, history, plus devops docker-compose); `scheduler_job.py`
  wires them into one tick (fetch → score → cache → persist → broadcast). Verified end-to-end
  against live NOAA/FMI/Open-Meteo — not mocked. 50/50 backend tests pass; frontend builds clean.

Uncommitted since then (this session, on top of the still-unreviewed concurrent-session diffs
mentioned above):

- **FMI weather client fixes** (`weather/fmi_client.py`): cloud cover and visibility were
  never actually extracted from FMI's primary query (wrong/missing parameter names — `n_man`
  is the real cloud-cover param, not `cloudiness`); visibility had a bogus ×1000 unit
  conversion (FMI already returns meters). Also added a per-field gap-fill against the backup
  station query, since the primary `place=Rovaniemi` station never reports wind/pressure.
- **Regional Aurora Map** — a new feature, entirely additive (see its own section below).
- **AI cost control**: the aurora score's Claude adjustment is now gated to the astronomical
  `optimal_viewing_window` (~3.5h/night) instead of running on every ~50s tick around the
  clock. See `astronomy/magnetic.py::is_within_viewing_window` and how `scheduler_job.py` uses
  it. (The regional map originally had a second automatic Claude call too — a "best spot"
  narrative — but it was removed entirely once the map's score became a transparent 3-factor
  breakdown; see below. Combined, these two changes cut estimated AI cost from ~$65/month to
  near-zero: only the primary dashboard's aurora adjustment remains, ~$0.50-1/month.)
- Desktop layout changes: Kp Index + Dark Sky cards merged into one card, Aurora Score
  narrowed, Aurora Map given the freed-up width (`DesktopDashboard.jsx`).

## Regional Aurora Map (new this session)

A live map showing many Lapland towns at once, each with its own site-specific aurora score —
separate from (and not replacing) the single-location Rovaniemi dashboard. Self-contained in
`backend/app/modules/regional_aurora/` + `frontend/src/components/ui/RegionalAuroraMap.jsx`.

**Locations are real, not hand-typed, and not population-ranked.** Ranking by population
excludes small real aurora-tourism villages (Kilpisjärvi pop. 114, Levi pop. 600, etc.), so
`backend/scripts/build_regional_places.py` instead derives the list from GeoNames' free
per-country export, filtered to Finnish Lapland (admin1 code `19`) by *place type* (official
municipality seat, or any named populated place) — currently 30 real places, committed as
`regional_aurora/data/places.json`. Re-run that script with different country/admin1 args to
add Norway/Sweden later (explicitly planned, not yet done).

**Site score fuses three independent, deterministic factors** (no AI/LLM involved in any of
them — see `regional_aurora/site_score.py`):
1. **Aurora probability** — real per-location value from NOAA's OVATION model
   (`ovation_client.py`, free/no-key, cached 15 min), not a shared Kp scalar.
2. **Cloud cover** — Open-Meteo forecast **averaged over tonight's viewing window**, not
   instantaneous "current" cover (`weather/open_meteo_client.py::fetch_cloud_cover_forecast_batch`).
   Fetched as one batched multi-location request — firing one request per location instead
   hits Open-Meteo's rate limit past ~15-20 locations (hit this live during development).
3. **Light pollution — ✅ now active.** Originally planned against the World Atlas of Artificial
   Night Sky Brightness, but that's a 2.9GB file gated behind a manual request form — dropped
   in favor of a VIIRS annual nighttime-lights composite (Earth Observation Group / Colorado
   School of Mines, redistributed via Zenodo, public domain): only ~64MB, no login, and a
   different-but-correlated physical quantity (raw satellite-measured radiance vs. a modeled
   sky-brightness value) that's what most practical light-pollution tools use as a proxy
   anyway. `backend/scripts/build_light_pollution.py` now fetches it automatically — run
   `python scripts/build_light_pollution.py` (needs `pip install rasterio` first, one-time,
   never added to `requirements.txt` since the app never reads GeoTIFFs at runtime) and it just
   works, no manual download step. Already run once this session — real values are committed
   in `regional_aurora/data/light_pollution.json` (verified sensible: Rovaniemi pop. 65k
   brightest, tiny villages like Simo/Pyhäjärvi darkest). Re-run it to refresh against a newer
   year (edit `VIIRS_URL`'s year in the script) or after extending `places.json`.

**Deliberately deferred** (agreed in discussion, not started): terrain/horizon (DEM sightline
analysis — needs picking actual viewpoints, not town centers, so premature) and travel time
from the user's current position (needs a new geolocation-consent flow + a routing API — this
app has zero user-geolocation today).

**No AI anywhere in this feature.** An earlier version had an optional Claude Haiku "best spot
tonight, and why" narrative on top of the score, but once the score was broken into visible
factors (probability/cloud/light pollution) that sentence was just restating numbers already
on screen — removed entirely (`ai_summary.py` deleted) rather than kept as one more moving
part. "Best right now" is instead derived client-side: `useRegionalAurora.js` picks the
highest-`score` point from data it already has (`Array.reduce`, no extra call, no extra
state) — see `RegionalAuroraMap.jsx`'s star-badge line above the map.

New endpoint: `GET /api/regional-aurora/latest`. New frontend surfaces: a "Map" tab in the
mobile "More" menu, and a row on the desktop dashboard — both share the same
`RegionalAuroraMap` component (`embedded` prop toggles standalone-page vs. embedded styling,
same convention as `ChatPanel`).

## How to run it

```
make dev      # docker compose up -d --build — postgres, backend (hot-reload), frontend (hot-reload)
make logs
make health   # curl backend /api/health and frontend root
make down
```

Or locally without Docker (this is how it's currently running):
```
cd backend && ./venv/bin/uvicorn app.main:app --reload --port 8000
cd frontend && npm start
```

Backend tests: `cd backend && ./venv/bin/pytest tests/ -v` (50 tests; 49 pass, 1 known
pre-existing flake — `test_history_repository.py`'s round-trip test can see extra rows if a
live backend's scheduler is ticking against the same shared dev Postgres DB while the suite
runs; unrelated to any of this session's changes, re-run in isolation if it matters).

A local Postgres (Homebrew, `postgresql@14`) is already running on `localhost:5432` with a
database named `aurora_int` already created and migrated (`alembic upgrade head` has been run
against it). Don't recreate it.

## What's real vs. stubbed

**Fully live**: space weather (NOAA), weather (FMI, falls back to Open-Meteo — bugs fixed this
session, see above), astronomy (sun/moon/dark-sky math), the aurora scorer (one canonical
formula — see `backend/app/modules/aurora/scorer.py`), history persistence to Postgres,
WebSocket broadcast, and all three of the regional aurora map's site-score factors (aurora
probability, cloud cover, light pollution — see above).

**Fixed this session**: the *primary* single-location dashboard's Dark Sky card used to guess
Bortle by a substring match on the city name ("rovaniemi" in the name → hardcoded Bortle 3,
which is genuinely-dark-countryside territory — wrong for a 65,000-person city). It now reads
`regional_aurora/data/light_pollution.json` (the real VIIRS-derived data) and rescales it onto
a 3-6 Bortle range (see `astronomy/darksky.py::_bortle_from_light_pollution` for why not the
full 1-9 — none of the Lapland towns are true urban cores, so this is a relative rescaling of
one region's data, not a calibrated absolute conversion). Verified live: Rovaniemi now reports
Bortle 6 instead of 3, and at Kp 2.0 the Dark Sky banner correctly flips to "Location Too
Bright" — the first time that code path has actually rendered, since the old placeholder made
the banner read "visible" almost unconditionally. Falls back to the old name-based guess only
for a city outside the curated dataset (dead code today — `DEFAULT_CITY` is fixed to Rovaniemi
in v1 — but kept in case that ever changes).

**Active now (was not, as of the last handoff)**: `CLAUDE_API_KEY` **is** set in
`backend/.env` — the aurora score's AI adjustment and AI chat both work live. Both are still
bounded/optional by design (never authoritative, degrade to "unavailable" on failure) — see
`aurora/ai_enhancer.py`. The score adjustment is gated to the nightly viewing window for cost
control (see above); AI chat is user-triggered so it isn't. The regional map has no AI call at
all (see its section above).

**Known placeholder — webcams**: the webcam URLs in `backend/app/modules/vision/webcam_config.py`
are inherited from the old project's config and were already flagged as example/placeholder
links there too — they 404/SSL-fail live (confirmed, still true). The vision pipeline itself
works (tested against synthetic images); it just has no real camera feed to point at yet.

**Deliberately not built**: licensing/paywall (see
`backend/app/modules/licensing/README.md`); terrain/horizon and travel-time factors for the
regional map (see above).

## Next steps, roughly in priority order

1. Review and commit (or discard) everything uncommitted — both the original concurrent
   session's diffs and this session's regional-aurora-map work. Nothing has been committed
   since `b48a3d9`.
2. Source real webcam URLs to replace the placeholders in `vision/webcam_config.py`.
3. If wanted: extend the regional map to Norway/Sweden (`build_regional_places.py`, new
   country/admin1 args) — explicitly planned, deferred.
4. If wanted: terrain/horizon and travel-time factors for the regional map — deferred pending
   a decision on whether the map targets towns or specific viewpoints, and whether to add user
   geolocation.
