# Aurora Finder — Agent Contracts

This is the interface every module/agent builds against. It is locked before parallel work
starts — changing it requires updating this doc first, then every consumer.

Source of truth for the schema itself: `backend/app/modules/dashboard/schemas.py` (pydantic).
This doc explains and indexes it; if the two ever disagree, the code wins and this doc is stale
and should be fixed.

**Tier gating (auth/billing):** `space_weather.kp_forecast`, `space_weather.flares`, and
`astronomy.optimal_viewing_window` are trimmed to empty/null for free-tier callers — the shape
below is always present, but those three fields come back empty unless the caller resolves to
`"premium"` (see `dashboard/service.py::build_free_snapshot_dict` and `auth/dependencies.py`).
`tonight` is split: `outlook` is free, `kp_max` and `cloud_cover_pct` come back null for free callers.
Every other field is unconditionally free. Do not add new gated fields without updating both
`dashboard/service.py`'s trim function and this note.

## 1. `DashboardSnapshot` — the one shared payload

Top-level fields:

| Field | Type | Notes |
|---|---|---|
| `type` | `"dashboard.snapshot"` | WS messages only; REST responses omit it |
| `generated_at` | ISO datetime (UTC) | When this snapshot was produced |
| `space_weather` | `SpaceWeather` | NOAA-sourced — owned by `backend` (module: `space_weather`) |
| `weather` | `Weather` | FMI/Open-Meteo-sourced — owned by `backend` (module: `weather`) |
| `astronomy` | `Astronomy` | Pure math — owned by `backend` (module: `astronomy`) |
| `aurora` | `AuroraScore` | Owned by `ai-specialist` (module: `aurora`) |
| `webcams` | `WebcamObservation[]` | Owned by `ai-specialist` (module: `vision`) |
| `location` | `Location` | The tick's default (Rovaniemi) over WebSocket/`/latest`; `GET /api/dashboard/at` returns the same shape for a curated place or a browser location |
| `tonight` | `TonightForecast \| null` | Outlook for the coming night, shown before dark (`dashboard/tonight.py`); null when the Kp or cloud forecast is missing |

### `SpaceWeather`
- `kp: {value, time_tag, estimated}` — current Kp. `estimated: true` is NOAA's minute-by-minute estimate; `false` is the official 3-hour index, the fallback
- `kp_forecast: [{time_tag, kp}]` — 3-day forecast points
- `solar_wind: {speed, density, temperature, bz, bt, bz_latest, bz_time}` — km/s, p/cm3, K, nT, nT. `bz`/`bt` are 10-minute averages (what the score uses); `bz_latest` is the newest one-minute reading, measured at `bz_time`
- `xray: {flux, xray_class, trend}` — W/m2, "C"/"M"/"X" etc, rising/falling/stable
- `flares: [{flare_class, peak_time, estimated_arrival}]` — `estimated_arrival` = `peak_time + 48h` heuristic

### `Weather`
- `source: "fmi" | "open_meteo"` — which upstream actually answered this tick
- `temperature_c`, `feels_like_c` (NWS wind-chill/heat-index formula, computed server-side)
- `cloud_cover_pct`, `humidity_pct`, `wind_speed_kmh`, `wind_direction_deg`, `pressure_hpa`, `visibility_m`

### `Astronomy`
- `moon: {phase_name, illumination_pct, phase}`
- `sun_elevation_deg`, `twilight_type` (Daylight/Civil/Nautical/Astronomical Night), `is_astronomical_night`
- `magnetic_midnight_local` — "HH:MM" local
- `optimal_viewing_window: {start, end}` — intersection of darkness + magnetic-midnight window
- `dark_sky: {local_bortle, required_bortle, is_visible, nearest_place?, nearest_distance_km?, estimated}` (the last three only matter for a browser location: Bortle borrowed from the nearest curated place, or `estimated` if none is within 100 km)

### `AuroraScore` — one canonical score, not four
- `score` — the number the UI shows: `base_score + ai_adjustment`, clamped 0-100
- `base_score` — deterministic heuristic (kp + solar wind + cloud cover), **always authoritative**
- `ai_adjustment` — bounded `[-10, 10]`, `0` if AI unavailable/failed/timed out
- `ai_available` — whether the AI adjustment actually ran this tick
- `ai_rationale` — one-line reason from the model, or `null`
- `confidence` — 10-95, data-completeness + timing based
- `key_factors: [{name, impact, value}]` — for UI factor chips

### `WebcamObservation`
- `id`, `aurora_probability` (`null` if webcam unreachable that tick), `detected_colors[]`, `confidence`

### `TonightForecast`
- `outlook` — `go_out` / `worth_a_look` / `low_chance` / `stay_in` / `hidden_by_cloud` / `far_south` / `no_dark_hours`; fixed rules, no AI
- `kp_max`, `cloud_cover_pct` — highest forecast Kp and average forecast cloud during `optimal_viewing_window` (premium)

## 2. Endpoints

| Method | Path | Owner | Notes |
|---|---|---|---|
| GET | `/api/health` | backend | `{"status": "ok", "service": "aurora-int-api"}` |
| GET | `/api/dashboard/latest` | backend | Returns `DashboardSnapshot` (minus `type`) from cache; `503` before first tick |
| WS | `/ws/dashboard` | backend | Sends current snapshot immediately on connect, then one message per tick |
| GET | `/api/history/range?from=&to=` | database | Returns array of persisted snapshots/rollups in the range |
| POST | `/api/ai/chat` | ai-specialist | `{"message": str}` in, `{"reply": str}` out — server-side Claude proxy |

Until `scheduler_job.py` is wired up (Phase 2), `/api/dashboard/latest` and `/ws/dashboard` serve
`app/modules/dashboard/fixture.py::build_fixture_snapshot()` — a hardcoded but schema-valid
snapshot. Build against this; don't block on live data sources.

## 3. Database — `aurora_int` (new Postgres DB, separate from ArcticDashboard's `arctic_licenses`)

`snapshots` — one row per scheduler tick (see `backend/app/modules/history/models.py` for the
canonical SQLAlchemy definition once written): `captured_at`, flattened space-weather/weather/aurora
columns matching the sections above, plus a `raw JSONB` column holding the full snapshot for
forward-compatibility without a migration. `snapshots_hourly` — same shape, one row/hour,
AVG-aggregated, raw rows older than `HISTORY_RAW_RETENTION_DAYS` (default 7) are pruned after
rollup. `webcam_observations` — per-webcam-per-tick detection log.

Full column list lives in the plan file
(`~/.claude/plans/staged-discovering-sutherland.md`, section 4) and must match
`backend/app/modules/history/models.py` exactly — that file is the source of truth once it exists.

## 4. Module → agent ownership

| Module | Agent | Depends on |
|---|---|---|
| `app/core/*` | backend | none (built first) |
| `modules/dashboard` (schemas + router) | backend | none — this **is** the contract |
| `modules/space_weather`, `modules/weather` | backend | this doc §1 |
| `modules/astronomy` | backend | this doc §1 |
| `modules/aurora` | ai-specialist | `space_weather`/`weather`/`astronomy` schemas (can build against fixtures first) |
| `modules/vision` | ai-specialist | webcam config, `webcams` sub-schema |
| `modules/ai_chat` | ai-specialist | `core/ai_client.py`, `DashboardSnapshot` |
| `modules/history`, `alembic/` | database | `DashboardSnapshot` (defines `raw` JSONB + flattened columns) |
| `scheduler_job.py` | backend | ALL of the above finalized — integration point |
| `frontend/src/hooks`, `services` | frontend | this doc §1-2 — can build against the fixture, no backend needed |
| `frontend/src/components` | frontend | same |
| `docker-compose.yml`, Dockerfiles | devops | `requirements.txt` + `package.json` existing |
| `backend/tests/`, `docs/VERIFICATION.md` | qa-medic | module signatures from this doc |

## 5. Rules for changing this contract

1. Edit `backend/app/modules/dashboard/schemas.py` first — it's the real, type-checked source of truth.
2. Update this doc to match.
3. Announce the change — every other in-flight module may be building against the old shape.
