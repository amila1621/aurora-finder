from fastapi import APIRouter, Depends, HTTPException

from app.core.cache import regional_cache, regional_forecast_cache
from app.modules.auth.dependencies import require_viewing_entitlement

router = APIRouter()


@router.get("/api/regional-aurora/latest")
async def get_latest_regional_aurora() -> dict:
    cached = await regional_cache.get()
    if cached is None:
        raise HTTPException(status_code=503, detail="no data yet")
    return cached


@router.get("/api/regional-aurora/forecast", dependencies=[Depends(require_viewing_entitlement)])
async def get_regional_aurora_forecast() -> dict:
    cached = await regional_forecast_cache.get()
    if cached is None:
        raise HTTPException(status_code=503, detail="no data yet")
    return cached
