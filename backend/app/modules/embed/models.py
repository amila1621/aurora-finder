"""`embed_keys` — one row per issued widget key. Validity is never stored on the key itself: it
follows the linked `entitlements` row (so extending or ending a company's access is a single
entitlement change) plus an independent `revoked_at` kill switch."""

from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import ARRAY, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class EmbedKey(Base):
    __tablename__ = "embed_keys"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entitlement_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("entitlements.id"), nullable=False)
    # SHA-256 hex of the raw key; the raw key is shown once at grant time and never stored.
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(16), nullable=False)
    label: Mapped[str | None] = mapped_column(String(120))
    allowed_domains: Mapped[list[str]] = mapped_column(ARRAY(String(255)), nullable=False)
    revoked_at: Mapped[object | None] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_embed_keys_key_hash", "key_hash", unique=True),
        Index("idx_embed_keys_entitlement_id", "entitlement_id"),
    )
