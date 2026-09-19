"""`admin_users` — accounts for the server-rendered admin UI. Deliberately a separate table from
`accounts`: no shared login, no self-signup, and an admin can never be a paying customer by accident.
Rows are created only through `python -m app.modules.admin.cli`."""

from __future__ import annotations

from sqlalchemy import BigInteger, Index, String, func
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(40), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    disabled_at: Mapped[object | None] = mapped_column(TIMESTAMP(timezone=True))
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())

    __table_args__ = (Index("idx_admin_users_username", "username", unique=True),)
