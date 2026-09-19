"""GET /embed/widget?key=...&widget=score|forecast|weather|map — the iframe target for the company-tier widgets.

Note the key travels in the URL (an iframe `src` can't carry headers). That is acceptable
here because an embed key only unlocks this one read-only card of near-public data, and is
revocable; it never resolves to an account session. `Referrer-Policy: no-referrer` keeps it
out of outbound Referer headers (the map page uses `strict-origin`: origin only, still no key).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache, regional_cache, regional_forecast_cache
from app.core.config import settings
from app.core.db import get_session
from app.modules.embed import service, widget

router = APIRouter()

_MESSAGES = {
    "revoked": "This widget has been disabled. Please contact Aurora Finder.",
    "expired": "This widget's license has expired. Please contact Aurora Finder to renew.",
    "not_started": "This widget's license is not active yet.",
}


# Fixed allowlist — never build a path from the request. Vendored Leaflet 1.9.4 (BSD-2, see
# static/LEAFLET_LICENSE) is served from our own origin so a paying customer's page never
# executes a third-party CDN script.
_ASSETS = {
    "leaflet.js": "application/javascript",
    "leaflet.css": "text/css",
    "map.js": "application/javascript",
}

# The map widget is the one page that runs script and loads images. Script and styles are
# limited to our own origin, images to OpenStreetMap tiles; still no network calls from JS
# (connect-src falls back to 'none') since the data is inlined into the page.
_CARD_CSP = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors {ancestors}"
_MAP_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src https://*.tile.openstreetmap.org data:; frame-ancestors {ancestors}"
)


def _html(body: str, status_code: int, frame_ancestors: str, *, map_page: bool = False) -> HTMLResponse:
    return HTMLResponse(
        body,
        status_code=status_code,
        headers={
            "Content-Security-Policy": (_MAP_CSP if map_page else _CARD_CSP).format(ancestors=frame_ancestors),
            # OSM's tile servers want a Referer; `strict-origin` sends only our origin, never the
            # path/query, so the embed key still can't leak.
            "Referrer-Policy": "strict-origin" if map_page else "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=30",
        },
    )


@router.get("/embed/assets/{name}", include_in_schema=False)
async def embed_asset(name: str) -> FileResponse:
    media_type = _ASSETS.get(name)
    if media_type is None:
        raise HTTPException(status_code=404)
    return FileResponse(widget.STATIC_DIR / name, media_type=media_type, headers={"Cache-Control": "public, max-age=86400"})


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

    if widget_type not in widget.WIDGET_TYPES:
        return _html(widget.render_message("Unknown widget type."), 400, ancestors)

    # Deliberately no fixture fallback (unlike /api/dashboard/latest): a paying company's site
    # must never render fake data.
    if widget_type == widget.MAP_WIDGET:
        regional = await regional_cache.get()
        if regional is None:
            return _html(widget.render_message("Map data is warming up. Please check back shortly."), 503, ancestors)
        forecast = await regional_forecast_cache.get()  # optional: without it the map shows only the live slot
        return _html(widget.render_map(regional, settings.FRONTEND_URL, forecast), 200, ancestors, map_page=True)

    renderer = widget.RENDERERS[widget_type]
    snapshot = await cache.get()
    if snapshot is None:
        return _html(widget.render_message("Aurora data is warming up. Please check back shortly."), 503, ancestors)

    return _html(renderer(snapshot, settings.FRONTEND_URL), 200, ancestors)
