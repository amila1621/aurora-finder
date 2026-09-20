"""REST + WebSocket endpoints for the dashboard snapshot.

Phase 0/1 (now): serves `build_fixture_snapshot()` so frontend/qa-medic agents
have something real to point at.
Phase 2 (integration): swap `_current_snapshot()` to read from `app.core.cache.cache`
once `scheduler_job.py` is wired up to populate it from live module services.
"""

import json
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect

from app.core.cache import cache
from app.core.config import settings
from app.core.websocket_manager import manager
from app.modules.astronomy.magnetic import is_within_viewing_window
from app.modules.auth.dependencies import get_current_tier, get_current_tier_ws
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.dashboard.location_service import LocationBusy, build_device_snapshot, build_location_snapshot
from app.modules.dashboard.places import PLACES, list_places, place_id
from app.modules.dashboard.schemas import DashboardSnapshot
from app.modules.dashboard.service import build_free_snapshot_dict

logger = logging.getLogger(__name__)

router = APIRouter()


async def _current_snapshot() -> DashboardSnapshot | None:
    cached = await cache.get()
    if cached is not None:
        return DashboardSnapshot.model_validate(cached)
    # No real tick has run yet (or scheduler_job.py isn't wired up yet) — fall back to the fixture
    # so downstream consumers always have something to render during Phase 0/1 development.
    return build_fixture_snapshot()


@router.get("/api/dashboard/latest")
async def get_latest_snapshot(tier: str = Depends(get_current_tier)) -> dict:
    snapshot = await _current_snapshot()
    if snapshot is None:
        raise HTTPException(status_code=503, detail="no data yet")
    return _for_tier(snapshot, tier)


def _for_tier(snapshot: DashboardSnapshot, tier: str) -> dict:
    full = snapshot.model_dump(mode="json", exclude={"type"})
    if tier == "premium":
        return full
    ai_window_active = is_within_viewing_window(snapshot.astronomy.optimal_viewing_window, datetime.now(UTC))
    return build_free_snapshot_dict(full, ai_window_active)


@router.get("/api/places")
async def get_places() -> list[dict]:
    """The places a viewer can pick for `/api/dashboard/at?place=<id>`."""
    return list_places()


@router.get("/api/dashboard/at")
async def get_snapshot_at(
    place: str | None = Query(None, max_length=64),
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    tier: str = Depends(get_current_tier),
) -> dict:
    """Snapshot for a curated place (`place`) or a browser-supplied location (`lat` + `lon`).

    Weather, astronomy and dark sky are for that location; Kp, solar wind and webcams are the
    tick's global values. The default place is served straight from the tick's snapshot, AI
    adjustment included; every other location gets the base score only.
    """
    has_coords = lat is not None and lon is not None
    if (place is not None) == has_coords or (lat is None) != (lon is None):
        raise HTTPException(status_code=422, detail="pass either place, or both lat and lon")
    if place is not None and place not in PLACES:
        raise HTTPException(status_code=404, detail="unknown place")

    cached = await cache.get()
    if cached is None:
        raise HTTPException(status_code=503, detail="no data yet")
    base = DashboardSnapshot.model_validate(cached)

    try:
        if place is None:
            snapshot = await build_device_snapshot(base, lat, lon)
        elif place == place_id(settings.DEFAULT_CITY):
            snapshot = base
        else:
            loc = PLACES[place]
            snapshot = await build_location_snapshot(base, loc["lat"], loc["lon"], loc["city"])
    except LocationBusy:
        raise HTTPException(status_code=429, detail="too many location lookups, retry shortly", headers={"Retry-After": "30"})
    return _for_tier(snapshot, tier)


@router.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket, tier: str = Depends(get_current_tier_ws)) -> None:
    await manager.connect(websocket, tier)
    try:
        snapshot = await _current_snapshot()
        if snapshot is not None:
            if tier == "premium":
                await websocket.send_text(snapshot.model_dump_json())
            else:
                full = snapshot.model_dump(mode="json")
                ai_window_active = is_within_viewing_window(snapshot.astronomy.optimal_viewing_window, datetime.now(UTC))
                await websocket.send_text(json.dumps(build_free_snapshot_dict(full, ai_window_active)))
        while True:
            # Client isn't expected to send anything meaningful; this just keeps the
            # receive loop alive so we notice disconnects promptly.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)
