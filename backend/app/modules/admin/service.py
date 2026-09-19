"""Admin-side entitlement operations that aren't tied to the company/embed feature."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.auth import security
from app.modules.auth import service as auth_service
from app.modules.auth.models import Account, Entitlement

ADMIN_SOURCE = "admin_grant"
MAX_GRANT_SPAN = timedelta(days=5 * 366)


async def grant_premium(
    session: AsyncSession, email: str, starts_at: datetime | None, expires_at: datetime
) -> tuple[Account, Entitlement]:
    """Comped/partnership premium access for an explicit window (no payment involved).
    Raises ValueError for a window that is empty, already over, or implausibly long."""
    now = datetime.now(UTC)
    starts_at = starts_at or now
    if expires_at <= starts_at:
        raise ValueError("expires_at must be after starts_at")
    if expires_at <= now:
        raise ValueError("expires_at is already in the past")
    if expires_at - starts_at > MAX_GRANT_SPAN:
        raise ValueError("grant window may not exceed 5 years")

    account = await auth_service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
    entitlement = Entitlement(
        account_id=account.id, plan="comped", source=ADMIN_SOURCE, starts_at=starts_at, expires_at=expires_at
    )
    session.add(entitlement)
    await session.commit()
    return account, entitlement


async def end_entitlement(
    session: AsyncSession, entitlement_id: int
) -> Literal["ended", "not_found", "not_admin_grant"]:
    """Ends an admin-granted entitlement now. Stripe purchases are refused on purpose — those
    are handled through Stripe (refunds), never by silently cutting off a paying customer."""
    entitlement = await session.get(Entitlement, entitlement_id)
    if entitlement is None:
        return "not_found"
    if entitlement.source != ADMIN_SOURCE:
        return "not_admin_grant"
    now = datetime.now(UTC)
    if entitlement.expires_at > now:
        entitlement.expires_at = now
        await session.commit()
    return "ended"


def signup_url_for(account: Account) -> str | None:
    """Link for setting a first password, or None if the account already has one. The token rides
    in the URL fragment, so it never reaches server logs or Referer headers."""
    if account.password_hash is not None:
        return None
    token = security.create_signup_token(account.id, account.email)
    return f"{settings.FRONTEND_URL.rstrip('/')}/create-password#token={token}"
