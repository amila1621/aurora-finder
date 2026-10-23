"""REST endpoint for querying persisted history — see docs/AGENT_CONTRACTS.md §2.

GET /api/history/range?from=<iso>&to=<iso>
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.dependencies import require_viewing_entitlement
from app.modules.history import service

router = APIRouter()


@router.get("/api/history/range", dependencies=[Depends(require_viewing_entitlement)])
async def get_history_range(
    from_: str | None = Query(default=None, alias="from"),
    to_: str | None = Query(default=None, alias="to"),
    hourly: bool = Query(default=False),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    if not from_ or not to_:
        raise HTTPException(status_code=400, detail="both 'from' and 'to' query params are required")

    try:
        from_ts = datetime.fromisoformat(from_)
        to_ts = datetime.fromisoformat(to_)
    except ValueError:
        raise HTTPException(status_code=400, detail="'from'/'to' must be ISO 8601 datetimes")

    if from_ts >= to_ts:
        raise HTTPException(status_code=400, detail="'from' must be earlier than 'to'")

    return await service.get_range(session, from_ts, to_ts, use_hourly=hourly)
