"""FastAPI `Depends()`-injectable auth checks — usable identically in REST routes and
`@router.websocket(...)` functions.

`get_current_account`/`get_current_tier` never raise — an absent or invalid token simply
resolves to "not logged in" / "free" tier, since REST endpoints like
GET /api/dashboard/latest must stay reachable by anonymous free users. Only
`require_entitlement` raises, and only when used as a route-level dependency that's
meant to gate the whole endpoint (e.g. /api/history/range).
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import Depends, Header, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth import security, service
from app.modules.auth.models import Account


def _strip_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        return None
    return authorization[len(prefix) :]


async def get_current_account(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> Account | None:
    return await service.get_account_by_raw_token(_strip_bearer(authorization), session)


async def get_current_account_ws(
    token: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> Account | None:
    # `token` here is a short-lived ws_ticket (see POST /api/auth/ws-ticket), never the real
    # access token — browser WebSocket can't set an Authorization header, and a long-lived
    # bearer credential must not travel in a URL (browser history, proxy/access logs).
    return await service.get_account_by_ws_ticket(token, session)


async def get_current_tier(
    account: Account | None = Depends(get_current_account),
    session: AsyncSession = Depends(get_session),
) -> str:
    return await service.get_tier_for_account(account, session)


async def get_current_tier_ws(
    account: Account | None = Depends(get_current_account_ws),
    session: AsyncSession = Depends(get_session),
) -> str:
    return await service.get_tier_for_account(account, session)


async def require_entitlement(tier: str = Depends(get_current_tier)) -> None:
    if tier != "premium":
        raise HTTPException(status_code=402, detail="A pass is required for this feature")


def preview_expiry(raw_ticket: str | None) -> datetime | None:
    """When a still-valid preview ticket stops counting, or None (absent, invalid or expired)."""
    claims = security.decode_preview_ticket(raw_ticket) if raw_ticket else None
    return datetime.fromtimestamp(claims["exp"], UTC) if claims else None


async def get_viewing_tier(
    tier: str = Depends(get_current_tier),
    x_aurora_preview: str | None = Header(default=None),
) -> str:
    """Tier for *viewing* premium data: a live preview ticket counts as premium. Anything that
    costs money (the AI chat) keeps using `get_current_tier`, so the preview never unlocks it."""
    if tier != "premium" and preview_expiry(x_aurora_preview) is not None:
        return "premium"
    return tier


async def require_viewing_entitlement(tier: str = Depends(get_viewing_tier)) -> None:
    if tier != "premium":
        raise HTTPException(status_code=402, detail="A pass is required for this feature")


async def get_ws_viewer(
    tier: str = Depends(get_current_tier_ws),
    preview: str | None = Query(default=None),
) -> tuple[str, datetime | None]:
    """The connection's tier plus, for free viewers, when their preview (if any) ends — the WS
    manager sends premium payloads until then."""
    return tier, None if tier == "premium" else preview_expiry(preview)
