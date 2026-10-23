"""Stripe checkout session creation + webhook handling for one-time day/3-day/week passes.

Passes are one-time purchases, not subscriptions — `mode="payment"`, no recurring price IDs.
Fulfillment (granting the entitlement) is gated on `payment_status == "paid"` and handled for
both `checkout.session.completed` (the common, synchronous-payment-method case) and
`checkout.session.async_payment_succeeded` (delayed payment methods, e.g. some bank debits —
dynamic payment methods are enabled since we deliberately never restrict
`payment_method_types`, so this path is reachable, not just theoretical).
"""

from __future__ import annotations

import secrets
from datetime import UTC, date, datetime, timedelta

import stripe
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.auth import security, service as auth_service
from app.modules.auth.models import Entitlement
from app.modules.billing.client import client
from app.modules.billing.pass_dates import pass_starts_at, today_in_finland, validate_start_date
from app.modules.billing.schemas import Plan, SessionStatusResponse

PLAN_PRICE_IDS: dict[Plan, str] = {
    "day": settings.STRIPE_PRICE_ID_DAY,
    "3day": settings.STRIPE_PRICE_ID_3DAY,
    "week": settings.STRIPE_PRICE_ID_WEEK,
}

# Keyed by str, not Plan: "month" is no longer sold, but a checkout started before it was
# dropped can still complete, and its webhook must fulfill rather than KeyError into a retry loop.
PLAN_DURATIONS: dict[str, timedelta] = {
    "day": timedelta(days=1),
    "3day": timedelta(days=3),
    "week": timedelta(days=7),
    "month": timedelta(days=30),  # legacy — not purchasable
}


def create_checkout_session(plan: Plan, start_date: date | None = None) -> tuple[str, str]:
    """Returns (checkout_url, checkout_nonce). The nonce is set by the router as an HttpOnly
    cookie on the browser that starts checkout, and passed to Stripe as `client_reference_id`
    — session-status later requires the cookie to match before it will mint a signup token,
    so knowing a session_id alone (which isn't secret — it travels in a URL) is never enough
    to obtain a credential for someone else's purchase.
    """
    nonce = secrets.token_urlsafe(32)
    params = {
        "mode": "payment",
        "line_items": [{"price": PLAN_PRICE_IDS[plan], "quantity": 1}],
        "success_url": f"{settings.FRONTEND_URL}/create-password?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{settings.FRONTEND_URL}/pricing?canceled=true",
        "metadata": {"plan": plan},
        "client_reference_id": nonce,
    }
    if start_date is not None and start_date > today_in_finland():
        # Read back by fulfill_checkout_session; also shown on the payment page and the receipt.
        params["metadata"]["start_date"] = start_date.isoformat()
        label = f"{start_date.day} {start_date:%b %Y}"
        params["custom_text"] = {
            "submit": {"message": f"Your pass starts on {label} at 12:00 Finnish time. You can change the date until then."}
        }
        params["payment_intent_data"] = {"description": f"Aurora Finder pass starting {label}"}
    session = client.checkout.sessions.create(params=params)
    return session.url, nonce


def _metadata_start_date(metadata) -> date | None:
    raw = metadata.get("start_date") if metadata else None
    try:
        return date.fromisoformat(raw) if raw else None
    except ValueError:
        return None


async def fulfill_checkout_session(session: AsyncSession, stripe_session: stripe.checkout.Session) -> None:
    """Grants the entitlement for a completed checkout. Called from both
    `checkout.session.completed` and `checkout.session.async_payment_succeeded` — see module
    docstring for why both matter."""
    if stripe_session.payment_status != "paid":
        return

    # Idempotency guard — Stripe retries webhook delivery, and both event types above can
    # legitimately reference the same session (e.g. `completed` arrives with payment_status
    # already "paid" for a synchronous method), so this also de-dupes across event types.
    existing = await session.execute(
        select(Entitlement.id).where(
            Entitlement.stripe_checkout_session_id == stripe_session.id
        )
    )
    if existing.scalar_one_or_none() is not None:
        return

    customer_details = stripe_session.customer_details
    email = customer_details.email if customer_details else None
    if not email:
        # Shouldn't happen — Stripe Checkout requires an email — but never raise into a 500
        # from a webhook handler over something we can't recover from anyway.
        return

    account = await auth_service.get_or_create_account_by_email(
        session, email, stripe_customer_id=stripe_session.customer
    )

    plan = stripe_session.metadata["plan"]
    starts_at = pass_starts_at(_metadata_start_date(stripe_session.metadata))
    entitlement = Entitlement(
        account_id=account.id,
        plan=plan,
        source="stripe",
        starts_at=starts_at,
        expires_at=starts_at + PLAN_DURATIONS[plan],
        stripe_checkout_session_id=stripe_session.id,
        stripe_payment_intent_id=stripe_session.payment_intent,
    )
    session.add(entitlement)
    await session.commit()


async def get_session_status(
    session: AsyncSession, checkout_session_id: str, checkout_nonce: str | None
) -> SessionStatusResponse:
    result = await session.execute(
        select(Entitlement).where(Entitlement.stripe_checkout_session_id == checkout_session_id)
    )
    entitlement = result.scalar_one_or_none()
    if entitlement is None:
        return SessionStatusResponse(status="pending")

    account = await auth_service.get_account_by_id(session, entitlement.account_id)
    if account is None:
        return SessionStatusResponse(status="pending")

    if account.password_hash is not None:
        return SessionStatusResponse(status="ready", already_has_password=True)

    # `checkout_session_id` alone is not a secret — it's echoed back in a URL (browser
    # history, referer headers, proxy logs) — so it must never be sufficient by itself to
    # mint a bearer credential. Require proof this is the same browser that started the
    # checkout: the nonce cookie set by POST /api/billing/checkout must match the
    # `client_reference_id` Stripe recorded for this session. Anyone probing with a bare
    # session_id (no matching cookie) gets an indistinguishable "pending" — no information
    # leak about whether the session/entitlement exists.
    if not checkout_nonce:
        return SessionStatusResponse(status="pending")
    stripe_session = client.checkout.sessions.retrieve(checkout_session_id)
    if not stripe_session.client_reference_id or not secrets.compare_digest(
        stripe_session.client_reference_id, checkout_nonce
    ):
        return SessionStatusResponse(status="pending")

    signup_token = security.create_signup_token(account.id, account.email)
    return SessionStatusResponse(status="ready", already_has_password=False, signup_token=signup_token)


class PassNotFound(Exception):
    pass


class PassNotChangeable(Exception):
    pass


async def change_pass_start_date(
    session: AsyncSession, account_id: int, entitlement_id: int, start_date: date
) -> Entitlement:
    """Moves a bought pass that hasn't started yet, keeping its length. Raises ValueError for a
    date outside the booking window, PassNotFound if it isn't this account's, and
    PassNotChangeable once it has started or if it was granted by an admin rather than bought."""
    validate_start_date(start_date)
    entitlement = await session.get(Entitlement, entitlement_id)
    if entitlement is None or entitlement.account_id != account_id:
        raise PassNotFound()
    now = datetime.now(UTC)
    if entitlement.source != "stripe" or entitlement.starts_at <= now:
        raise PassNotChangeable()
    length = entitlement.expires_at - entitlement.starts_at
    entitlement.starts_at = pass_starts_at(start_date, now)
    entitlement.expires_at = entitlement.starts_at + length
    await session.commit()
    return entitlement
