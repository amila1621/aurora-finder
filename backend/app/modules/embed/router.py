"""GET /embed/widget?key=...&widget=score|forecast|weather — the iframe target for the company-tier widgets.

Note the key travels in the URL (an iframe `src` can't carry headers). That is acceptable
here because an embed key only unlocks this one read-only card of near-public data, and is
revocable; it never resolves to an account session. `Referrer-Policy: no-referrer` keeps it
out of outbound Referer headers.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.config import settings
from app.core.db import get_session
from app.modules.embed import service, widget

router = APIRouter()

_MESSAGES = {
    "revoked": "This widget has been disabled. Please contact AuroraInt.",
    "expired": "This widget's license has expired. Please contact AuroraInt to renew.",
    "not_started": "This widget's license is not active yet.",
}


def _html(body: str, status_code: int, frame_ancestors: str) -> HTMLResponse:
    return HTMLResponse(
        body,
        status_code=status_code,
        headers={
            "Content-Security-Policy": (
                f"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors {frame_ancestors}"
            ),
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=30",
        },
    )


@router.get("/embed/widget", response_class=HTMLResponse)
async def embed_widget(
    key: str | None = Query(default=None, max_length=200),
    widget_type: str = Query(default="score", alias="widget", max_length=20),
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    resolved = await service.resolve_key(session, key) if key else None
    if resolved is None:
        return _html(widget.render_message("Widget not found."), 404, "'none'")

    embed_key, entitlement = resolved
    ancestors = service.frame_ancestors_for(embed_key.allowed_domains)

    status = service.key_status(embed_key, entitlement)
    if status != "active":
        return _html(widget.render_message(_MESSAGES[status]), 403, ancestors)

    renderer = widget.RENDERERS.get(widget_type)
    if renderer is None:
        return _html(widget.render_message("Unknown widget type."), 400, ancestors)

    # Deliberately no fixture fallback (unlike /api/dashboard/latest): a paying company's site
    # must never render fake data.
    snapshot = await cache.get()
    if snapshot is None:
        return _html(widget.render_message("Aurora data is warming up. Please check back shortly."), 503, ancestors)

    return _html(renderer(snapshot, settings.FRONTEND_URL), 200, ancestors)
