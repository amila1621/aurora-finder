"""Account lookup + tier resolution for the `auth` module."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth import security
from app.modules.auth.models import Account, Entitlement


async def get_or_create_account_by_email(
    session: AsyncSession, email: str, stripe_customer_id: str | None
) -> Account:
    normalized_email = email.strip().lower()
    result = await session.execute(select(Account).where(Account.email == normalized_email))
    account = result.scalar_one_or_none()
    if account is not None:
        if stripe_customer_id and not account.stripe_customer_id:
            account.stripe_customer_id = stripe_customer_id
            await session.flush()
        return account

    account = Account(email=normalized_email, stripe_customer_id=stripe_customer_id)
    session.add(account)
    await session.flush()
    return account


async def get_account_by_id(session: AsyncSession, account_id: int) -> Account | None:
    return await session.get(Account, account_id)


async def _account_from_claims(claims: dict | None, session: AsyncSession) -> Account | None:
    if claims is None:
        return None
    try:
        account_id = int(claims["sub"])
    except (KeyError, TypeError, ValueError):
        return None
    return await get_account_by_id(session, account_id)


async def get_account_by_raw_token(raw_token: str | None, session: AsyncSession) -> Account | None:
    if not raw_token:
        return None
    return await _account_from_claims(security.decode_access_token(raw_token), session)


async def get_account_by_ws_ticket(raw_ticket: str | None, session: AsyncSession) -> Account | None:
    """Resolves the WS connect query param — a short-lived ws_ticket, never the real access
    token (see security.py's WS_TICKET docstring for why)."""
    if not raw_ticket:
        return None
    return await _account_from_claims(security.decode_ws_ticket(raw_ticket), session)


async def get_active_entitlement(account: Account | None, session: AsyncSession) -> Entitlement | None:
    if account is None:
        return None
    now = datetime.now(UTC)
    result = await session.execute(
        select(Entitlement)
        .where(
            Entitlement.account_id == account.id,
            Entitlement.starts_at <= now,
            Entitlement.expires_at > now,
        )
        .order_by(Entitlement.expires_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_upcoming_entitlements(account: Account, session: AsyncSession) -> list[Entitlement]:
    """Passes that haven't started yet (bought in advance, or a future-dated admin grant)."""
    result = await session.execute(
        select(Entitlement)
        .where(Entitlement.account_id == account.id, Entitlement.starts_at > datetime.now(UTC))
        .order_by(Entitlement.starts_at)
    )
    return list(result.scalars())


async def get_tier_for_account(
    account: Account | None, session: AsyncSession
) -> Literal["free", "premium"]:
    entitlement = await get_active_entitlement(account, session)
    return "premium" if entitlement is not None else "free"
