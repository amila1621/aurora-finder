"""SQLAlchemy 2.0 declarative models for the `auth` module.

Two tables:
  - `accounts`      one row per person who has ever logged in (individual pass buyers today;
                     company/premium account types are Phase 2, see docs plan)
  - `entitlements`  one row per access grant (one Stripe purchase = one row); "premium" means
                     the account has at least one entitlement row with `expires_at` in the future

`entitlements.source` is currently always `"stripe"` — kept as a plain string (not a Postgres
ENUM) so Phase 2 can add `"admin_grant"`/`"company_seat"` values without a type migration.
"""

from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    # Null until the post-checkout "create your password" step completes.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    account_type: Mapped[str] = mapped_column(String(20), nullable=False, default="individual")
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_accounts_email", "email", unique=True),
        Index("idx_accounts_stripe_customer_id", "stripe_customer_id", unique=True),
    )


class Entitlement(Base):
    __tablename__ = "entitlements"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("accounts.id"), nullable=False)
    plan: Mapped[str] = mapped_column(String(20), nullable=False)  # "day" | "3day" | "week" (legacy: "month"), or "comped"/"company" for admin grants
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="stripe")
    starts_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    expires_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    # Idempotency guard: a webhook retry/duplicate event must not double-grant an entitlement.
    stripe_checkout_session_id: Mapped[str | None] = mapped_column(String(255))
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())

    __table_args__ = (
        Index(
            "idx_entitlements_account_expires",
            "account_id",
            "expires_at",
            postgresql_ops={"expires_at": "DESC"},
        ),
        Index("idx_entitlements_stripe_checkout_session_id", "stripe_checkout_session_id", unique=True),
    )
