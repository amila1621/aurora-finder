"""REST endpoints for login, post-checkout password creation, and session introspection.

POST /api/auth/login
POST /api/auth/set-password
GET  /api/auth/me
POST /api/auth/ws-ticket
POST /api/auth/preview-ticket
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.auth import security, service
from app.modules.auth.dependencies import get_current_account
from app.modules.auth.models import Account
from app.modules.auth.schemas import (
    LoginRequest,
    MeResponse,
    PreviewTicketResponse,
    UpcomingPass,
    SetPasswordRequest,
    TokenResponse,
    WsTicketResponse,
)

router = APIRouter()

PREVIEW_COOLDOWN_COOKIE = "aurora_preview_used"


@router.post("/api/auth/login")
async def login(body: LoginRequest, session: AsyncSession = Depends(get_session)) -> TokenResponse:
    result = await session.execute(select(Account).where(Account.email == body.email.strip().lower()))
    account = result.scalar_one_or_none()
    if account is None or account.password_hash is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not security.verify_password(body.password, account.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(access_token=security.create_access_token(account.id, account.email))


@router.post("/api/auth/set-password")
async def set_password(
    body: SetPasswordRequest, session: AsyncSession = Depends(get_session)
) -> TokenResponse:
    claims = security.decode_signup_token(body.token)
    if claims is None:
        raise HTTPException(status_code=401, detail="Invalid or expired signup link")

    account = await service.get_account_by_id(session, int(claims["sub"]))
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.password_hash is not None:
        raise HTTPException(status_code=409, detail="Account already set up — please log in")

    account.password_hash = security.hash_password(body.password)
    await session.commit()

    return TokenResponse(access_token=security.create_access_token(account.id, account.email))


@router.get("/api/auth/me")
async def me(
    account: Account | None = Depends(get_current_account),
    session: AsyncSession = Depends(get_session),
) -> MeResponse:
    if account is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    entitlement = await service.get_active_entitlement(account, session)
    upcoming = await service.get_upcoming_entitlements(account, session)
    return MeResponse(
        email=account.email,
        tier="premium" if entitlement is not None else "free",
        entitlement_expires_at=entitlement.expires_at if entitlement is not None else None,
        upcoming_passes=[
            UpcomingPass(
                id=e.id, plan=e.plan, starts_at=e.starts_at, expires_at=e.expires_at, can_change_date=e.source == "stripe"
            )
            for e in upcoming
        ],
    )


@router.post("/api/auth/ws-ticket")
async def ws_ticket(account: Account | None = Depends(get_current_account)) -> WsTicketResponse:
    """Exchanges a real (header-borne) access token for a 60s single-purpose ticket that's
    safe to place in the WS connect URL — see security.py's WS_TICKET docstring."""
    if account is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return WsTicketResponse(ws_ticket=security.create_ws_ticket(account.id))


@router.post("/api/auth/preview-ticket")
async def preview_ticket(request: Request, response: Response) -> PreviewTicketResponse:
    """A short premium preview for free viewers, minted once per page load — see
    dependencies.get_viewing_tier for what it unlocks. A cookie then refuses another one until
    PREMIUM_PREVIEW_COOLDOWN_SECONDS after this preview ends, so a refresh doesn't re-unlock.
    Clearing cookies or a private window gets around it — fine for a teaser."""
    if settings.PREMIUM_PREVIEW_SECONDS <= 0:
        raise HTTPException(status_code=404, detail="Not found")
    lockout = settings.PREMIUM_PREVIEW_SECONDS + settings.PREMIUM_PREVIEW_COOLDOWN_SECONDS
    if request.cookies.get(PREVIEW_COOLDOWN_COOKIE):
        raise HTTPException(status_code=429, detail="Preview already used", headers={"Retry-After": str(lockout)})
    response.set_cookie(
        key=PREVIEW_COOLDOWN_COOKIE,
        value="1",
        max_age=lockout,
        httponly=True,
        secure=True,
        samesite="none",  # same reason as the billing nonce cookie: frontend/backend differ by port in dev
        path="/api/auth/preview-ticket",
    )
    return PreviewTicketResponse(
        preview_ticket=security.create_preview_ticket(), expires_in=settings.PREMIUM_PREVIEW_SECONDS
    )
