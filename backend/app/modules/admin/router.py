from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.admin import service as admin_service
from app.modules.admin.dependencies import require_admin
from app.modules.auth import security
from app.modules.embed import service

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


class CompanyGrantRequest(BaseModel):
    email: EmailStr
    months: int = Field(ge=1, le=36)
    domains: list[str] = Field(min_length=1, max_length=20)
    label: str | None = Field(default=None, max_length=120)


class CompanyGrantResponse(BaseModel):
    account_id: int
    entitlement_id: int
    embed_key_id: int
    embed_key: str  # shown once — only its hash is stored
    allowed_domains: list[str]
    expires_at: datetime
    embed_snippet: str  # the default (score) widget
    embed_snippets: dict[str, str]  # every widget type -> iframe snippet


class RevokeResponse(BaseModel):
    revoked: bool


@router.post("/company-grants", response_model=CompanyGrantResponse)
async def create_company_grant(
    body: CompanyGrantRequest, session: AsyncSession = Depends(get_session)
) -> CompanyGrantResponse:
    try:
        grant = await service.grant_company(session, body.email, body.months, body.domains, body.label)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return CompanyGrantResponse(
        account_id=grant.account.id,
        entitlement_id=grant.entitlement.id,
        embed_key_id=grant.embed_key.id,
        embed_key=grant.raw_key,
        allowed_domains=grant.embed_key.allowed_domains,
        expires_at=grant.entitlement.expires_at,
        embed_snippet=service.embed_snippet(grant.raw_key, settings.BACKEND_PUBLIC_URL),
        embed_snippets={
            w: service.embed_snippet(grant.raw_key, settings.BACKEND_PUBLIC_URL, w) for w in service.WIDGET_SIZES
        },
    )


@router.post("/embed-keys/{key_id}/revoke", response_model=RevokeResponse)
async def revoke_embed_key(key_id: int, session: AsyncSession = Depends(get_session)) -> RevokeResponse:
    if not await service.revoke_key(session, key_id):
        raise HTTPException(status_code=404, detail="Embed key not found")
    return RevokeResponse(revoked=True)


class PremiumGrantRequest(BaseModel):
    email: EmailStr
    starts_at: AwareDatetime | None = None  # defaults to now
    expires_at: AwareDatetime


class PremiumGrantResponse(BaseModel):
    account_id: int
    entitlement_id: int
    email: str
    starts_at: datetime
    expires_at: datetime
    has_password: bool
    # Present only while the account has no password yet: a link the user opens to set one.
    # The token rides in the URL fragment so it never reaches server logs or Referer headers.
    signup_url: str | None


class EndEntitlementResponse(BaseModel):
    ended: bool


@router.post("/premium-grants", response_model=PremiumGrantResponse)
async def create_premium_grant(
    body: PremiumGrantRequest, session: AsyncSession = Depends(get_session)
) -> PremiumGrantResponse:
    try:
        account, entitlement = await admin_service.grant_premium(
            session, body.email, body.starts_at, body.expires_at
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    signup_url = None
    if account.password_hash is None:
        token = security.create_signup_token(account.id, account.email)
        signup_url = f"{settings.FRONTEND_URL.rstrip('/')}/create-password#token={token}"
    return PremiumGrantResponse(
        account_id=account.id,
        entitlement_id=entitlement.id,
        email=account.email,
        starts_at=entitlement.starts_at,
        expires_at=entitlement.expires_at,
        has_password=account.password_hash is not None,
        signup_url=signup_url,
    )


@router.post("/entitlements/{entitlement_id}/end", response_model=EndEntitlementResponse)
async def end_entitlement(entitlement_id: int, session: AsyncSession = Depends(get_session)) -> EndEntitlementResponse:
    outcome = await admin_service.end_entitlement(session, entitlement_id)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Entitlement not found")
    if outcome == "not_admin_grant":
        raise HTTPException(status_code=409, detail="Only admin-granted entitlements can be ended here")
    return EndEntitlementResponse(ended=True)
