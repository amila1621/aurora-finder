"""Company-tier grants and embed-key validation.

A company is an `Account` (`account_type="company"`) holding an admin-granted `Entitlement`
(`plan="company"`, `source="admin_grant"`) for a bulk period, plus one or more `EmbedKey`s bound
to that entitlement and to a domain allowlist. Because the entitlement is a normal one, the
company's account is also "premium" on the main dashboard for the same period.

Domain enforcement is the browser's `Content-Security-Policy: frame-ancestors` on the widget
response (see `frame_ancestors_for`) — that is what stops a leaked key being embedded on a site
that isn't allowed. The raw key is only ever returned once, at grant time.
"""

from __future__ import annotations

import hashlib
import re
import secrets
from calendar import monthrange
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth import service as auth_service
from app.modules.auth.models import Account, Entitlement
from app.modules.embed.models import EmbedKey

KEY_PREFIX = "aik_"

# Strict on purpose: these strings are interpolated into a response header, so anything that
# could carry a scheme, path, space, `;` or CR/LF must be rejected here, not escaped later.
_DOMAIN_RE = re.compile(r"^(\*\.)?[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")

KeyStatus = Literal["active", "not_started", "expired", "revoked"]


@dataclass(frozen=True)
class CompanyGrant:
    account: Account
    entitlement: Entitlement
    embed_key: EmbedKey
    raw_key: str


def normalize_domains(domains: list[str]) -> list[str]:
    """Lowercases, de-dupes, and validates. Accepts `example.com`, `*.example.com` (subdomains
    only, not the apex — list both if needed) and bare `localhost`."""
    cleaned: list[str] = []
    for raw in domains:
        d = raw.strip().lower()
        if d != "localhost" and not _DOMAIN_RE.match(d):
            raise ValueError(f"invalid domain: {raw!r} (use e.g. example.com or *.example.com)")
        if d not in cleaned:
            cleaned.append(d)
    if not cleaned:
        raise ValueError("at least one domain is required")
    return cleaned


def frame_ancestors_for(domains: list[str]) -> str:
    sources: list[str] = []
    for d in domains:
        if d == "localhost":
            sources += ["http://localhost:*", "https://localhost:*"]
        else:
            sources.append(f"https://{d}")
    return " ".join(sources)


def generate_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def add_months(start: datetime, months: int) -> datetime:
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    day = min(start.day, monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


async def grant_company(
    session: AsyncSession, email: str, months: int, domains: list[str], label: str | None = None
) -> CompanyGrant:
    allowed = normalize_domains(domains)
    account = await auth_service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
    account.account_type = "company"

    starts_at = datetime.now(UTC)
    entitlement = Entitlement(
        account_id=account.id,
        plan="company",
        source="admin_grant",
        starts_at=starts_at,
        expires_at=add_months(starts_at, months),
    )
    session.add(entitlement)
    await session.flush()

    raw_key = generate_key()
    embed_key = EmbedKey(
        entitlement_id=entitlement.id,
        key_hash=hash_key(raw_key),
        key_prefix=raw_key[: len(KEY_PREFIX) + 4],
        label=label,
        allowed_domains=allowed,
    )
    session.add(embed_key)
    await session.commit()
    return CompanyGrant(account=account, entitlement=entitlement, embed_key=embed_key, raw_key=raw_key)


async def issue_key(
    session: AsyncSession, entitlement_id: int, domains: list[str], label: str | None = None
) -> tuple[EmbedKey, str] | None:
    """Mints an additional embed key on an existing company entitlement (the original raw key
    can't be recovered, so this is how a company gets fresh widget code). Returns None if the
    entitlement isn't an admin-granted company one. Raises ValueError for bad domains."""
    allowed = normalize_domains(domains)
    entitlement = await session.get(Entitlement, entitlement_id)
    if entitlement is None or entitlement.plan != "company" or entitlement.source != "admin_grant":
        return None
    raw_key = generate_key()
    embed_key = EmbedKey(
        entitlement_id=entitlement.id,
        key_hash=hash_key(raw_key),
        key_prefix=raw_key[: len(KEY_PREFIX) + 4],
        label=label,
        allowed_domains=allowed,
    )
    session.add(embed_key)
    await session.commit()
    return embed_key, raw_key


async def resolve_key(session: AsyncSession, raw_key: str) -> tuple[EmbedKey, Entitlement] | None:
    result = await session.execute(
        select(EmbedKey, Entitlement)
        .join(Entitlement, Entitlement.id == EmbedKey.entitlement_id)
        .where(EmbedKey.key_hash == hash_key(raw_key))
    )
    row = result.first()
    return (row[0], row[1]) if row else None


def key_status(embed_key: EmbedKey, entitlement: Entitlement, now: datetime | None = None) -> KeyStatus:
    now = now or datetime.now(UTC)
    if embed_key.revoked_at is not None:
        return "revoked"
    if now < entitlement.starts_at:
        return "not_started"
    if now >= entitlement.expires_at:
        return "expired"
    return "active"


async def revoke_key(session: AsyncSession, key_id: int) -> bool:
    embed_key = await session.get(EmbedKey, key_id)
    if embed_key is None:
        return False
    if embed_key.revoked_at is None:
        embed_key.revoked_at = datetime.now(UTC)
        await session.commit()
    return True


# widget -> (iframe width, height, title)
WIDGET_SIZES = {"score": (360, 300, "Aurora forecast"), "forecast": (360, 300, "Kp forecast"), "weather": (360, 330, "Current weather"), "map": (360, 440, "Aurora map")}


def embed_snippet(raw_key: str, backend_public_url: str, widget: str = "score") -> str:
    width, height, title = WIDGET_SIZES[widget]
    query = f"key={raw_key}" if widget == "score" else f"key={raw_key}&widget={widget}"
    src = f"{backend_public_url.rstrip('/')}/embed/widget?{query}"
    return f'<iframe src="{src}" width="{width}" height="{height}" style="border:0" loading="lazy" title="{title}"></iframe>'
