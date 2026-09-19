from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.admin.dependencies import require_admin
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
