from __future__ import annotations

import hmac

from fastapi import Header, HTTPException

from app.core.config import settings


async def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    """Static shared-secret gate for /api/admin/*. With ADMIN_API_KEY unset the routes answer
    404, so a deployment that never configured admin access doesn't advertise the surface."""
    configured = settings.ADMIN_API_KEY
    if not configured:
        raise HTTPException(status_code=404, detail="Not Found")
    if not x_admin_key or not hmac.compare_digest(x_admin_key.encode(), configured.encode()):
        raise HTTPException(status_code=401, detail="Invalid admin key")
