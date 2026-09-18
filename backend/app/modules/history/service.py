"""Thin service layer between the `history` router and repository.

Kept intentionally small right now — the interesting logic (flattening, aggregation,
pruning) lives in `repository.py`. This module is the seam where request validation
and any future business rules (auth, rate limiting, caching) attach without the
router needing to know about SQLAlchemy sessions directly.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.history import repository


async def get_range(
    session: AsyncSession, from_ts: datetime, to_ts: datetime, use_hourly: bool = False
) -> list[dict]:
    return await repository.query_range(session, from_ts, to_ts, use_hourly=use_hourly)
