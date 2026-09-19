"""Admin user accounts (separate from customer `accounts`) — create, authenticate, disable."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.models import AdminUser
from app.modules.auth import security

_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,39}$")
MIN_PASSWORD_LENGTH = 12
_BCRYPT_MAX_BYTES = 72  # bcrypt silently ignores anything longer, so reject it instead


def normalize_username(username: str) -> str:
    name = username.strip().lower()
    if not _USERNAME_RE.match(name):
        raise ValueError("username must be 3-40 chars: lowercase letters, digits, '.', '_' or '-'")
    return name


def validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"password must be at least {MIN_PASSWORD_LENGTH} characters")
    if len(password.encode("utf-8")) > _BCRYPT_MAX_BYTES:
        raise ValueError(f"password must be at most {_BCRYPT_MAX_BYTES} bytes")


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return security.hash_password("timing-equalizer-not-a-real-password")


async def get_by_username(session: AsyncSession, username: str) -> AdminUser | None:
    result = await session.execute(select(AdminUser).where(AdminUser.username == username.strip().lower()))
    return result.scalar_one_or_none()


async def create_admin_user(session: AsyncSession, username: str, password: str) -> AdminUser:
    name = normalize_username(username)
    validate_password(password)
    if await get_by_username(session, name) is not None:
        raise ValueError(f"admin user {name!r} already exists")
    user = AdminUser(username=name, password_hash=security.hash_password(password))
    session.add(user)
    await session.commit()
    return user


async def set_password(session: AsyncSession, username: str, password: str) -> bool:
    validate_password(password)
    user = await get_by_username(session, username)
    if user is None:
        return False
    user.password_hash = security.hash_password(password)
    await session.commit()
    return True


async def set_disabled(session: AsyncSession, username: str, disabled: bool) -> bool:
    user = await get_by_username(session, username)
    if user is None:
        return False
    user.disabled_at = datetime.now(UTC) if disabled else None
    await session.commit()
    return True


async def list_users(session: AsyncSession) -> list[AdminUser]:
    return list((await session.execute(select(AdminUser).order_by(AdminUser.id))).scalars())


async def authenticate(session: AsyncSession, username: str, password: str) -> AdminUser | None:
    """Always performs one bcrypt verification, even for an unknown/disabled user, so response
    time doesn't reveal which usernames exist."""
    user = await get_by_username(session, username)
    hash_to_check = user.password_hash if user is not None else _dummy_hash()
    ok = security.verify_password(password, hash_to_check)
    if user is None or user.disabled_at is not None or not ok:
        return None
    return user


async def get_active_admin(session: AsyncSession, admin_id: int) -> AdminUser | None:
    user = await session.get(AdminUser, admin_id)
    return user if user is not None and user.disabled_at is None else None
