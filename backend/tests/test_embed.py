"""Company tier: grant/key logic (service) and the iframe widget endpoint, against the local
Postgres via an in-process ASGI transport."""

import json
import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.cache import cache, regional_cache, regional_forecast_cache
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth.models import Account, Entitlement
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.embed import service, widget
from app.modules.embed.models import EmbedKey

pytestmark = pytest.mark.asyncio

EMAIL = "embed-test-company@example.com"


@pytest_asyncio.fixture
async def session():
    await engine.dispose()
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


@pytest_asyncio.fixture
async def http_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture(autouse=True)
async def cleanup(session):
    yield
    account_ids = select(Account.id).where(Account.email == EMAIL)
    entitlement_ids = select(Entitlement.id).where(Entitlement.account_id.in_(account_ids))
    await session.execute(delete(EmbedKey).where(EmbedKey.entitlement_id.in_(entitlement_ids)))
    await session.execute(delete(Entitlement).where(Entitlement.account_id.in_(account_ids)))
    await session.execute(delete(Account).where(Account.email == EMAIL))
    await session.commit()
    await cache.set(None)
    await regional_cache.set(None)
    await regional_forecast_cache.set(None)


class TestNormalizeDomains:
    async def test_lowercases_and_dedupes(self):
        assert service.normalize_domains(["Example.COM", "example.com", "*.example.com"]) == [
            "example.com",
            "*.example.com",
        ]

    async def test_allows_localhost(self):
        assert service.normalize_domains(["localhost"]) == ["localhost"]

    @pytest.mark.parametrize(
        "bad",
        ["https://example.com", "example.com/path", "exa mple.com", "example.com;", "a.com\r\nX: y", "*", "*example.com", "com", ""],
    )
    async def test_rejects_values_that_could_break_the_csp_header(self, bad):
        with pytest.raises(ValueError):
            service.normalize_domains([bad])

    async def test_requires_at_least_one(self):
        with pytest.raises(ValueError):
            service.normalize_domains([])


class TestHelpers:
    async def test_add_months_clamps_to_month_end(self):
        assert service.add_months(datetime(2026, 1, 31, tzinfo=UTC), 1) == datetime(2026, 2, 28, tzinfo=UTC)

    async def test_add_months_crosses_year(self):
        assert service.add_months(datetime(2026, 11, 15, tzinfo=UTC), 3) == datetime(2027, 2, 15, tzinfo=UTC)

    async def test_frame_ancestors(self):
        assert service.frame_ancestors_for(["example.com", "*.example.com"]) == (
            "https://example.com https://*.example.com"
        )
        assert "http://localhost:*" in service.frame_ancestors_for(["localhost"])

    async def test_hash_is_stable_and_not_the_key(self):
        assert service.hash_key("k") == service.hash_key("k") != "k"


class TestGrant:
    async def test_creates_company_account_entitlement_and_hashed_key(self, session):
        grant = await service.grant_company(session, EMAIL, 3, ["example.com"], "Example Tours")
        assert grant.account.account_type == "company"
        assert grant.entitlement.plan == "company" and grant.entitlement.source == "admin_grant"
        assert grant.entitlement.expires_at > service.add_months(datetime.now(UTC), 2)
        assert grant.raw_key.startswith(service.KEY_PREFIX)
        assert grant.embed_key.key_hash == service.hash_key(grant.raw_key)
        assert grant.raw_key not in (grant.embed_key.key_hash, grant.embed_key.key_prefix)

    async def test_resolve_and_status(self, session):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        resolved = await service.resolve_key(session, grant.raw_key)
        assert resolved is not None
        key, entitlement = resolved
        assert service.key_status(key, entitlement) == "active"
        assert service.key_status(key, entitlement, datetime.now(UTC) + timedelta(days=400)) == "expired"
        assert service.key_status(key, entitlement, datetime.now(UTC) - timedelta(days=1)) == "not_started"
        assert await service.resolve_key(session, "aik_nope") is None

    async def test_revoke(self, session):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        assert await service.revoke_key(session, grant.embed_key.id) is True
        key, entitlement = await service.resolve_key(session, grant.raw_key)
        assert service.key_status(key, entitlement) == "revoked"
        assert await service.revoke_key(session, 999999999) is False


class TestWidgetEndpoint:
    async def _grant(self, session, domains=("example.com",)):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        return await service.grant_company(session, EMAIL, 1, list(domains))

    async def test_active_key_renders_card_with_frame_ancestors(self, session, http_client):
        grant = await self._grant(session, ("example.com", "*.example.com"))
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 200
        csp = res.headers["content-security-policy"]
        assert "frame-ancestors https://example.com https://*.example.com" in csp
        assert "x-frame-options" not in res.headers
        assert res.headers["referrer-policy"] == "no-referrer"
        assert "Aurora visibility now" in res.text and "Kp index" in res.text
        assert grant.raw_key not in res.text

    async def test_unknown_or_missing_key_is_404_and_unframeable(self, http_client):
        for params in ({"key": "aik_doesnotexist"}, {}):
            res = await http_client.get("/embed/widget", params=params)
            assert res.status_code == 404
            assert "frame-ancestors 'none'" in res.headers["content-security-policy"]

    async def test_revoked_key_is_403(self, session, http_client):
        grant = await self._grant(session)
        await service.revoke_key(session, grant.embed_key.id)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 403 and "disabled" in res.text

    async def test_expired_key_is_403(self, session, http_client):
        grant = await self._grant(session)
        grant.entitlement.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.add(grant.entitlement)
        await session.commit()
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 403 and "expired" in res.text

    async def test_no_snapshot_yet_is_503_never_fixture_data(self, session, http_client):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        await cache.set(None)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 503 and "warming up" in res.text

    async def test_city_is_html_escaped(self, session, http_client):
        grant = await self._grant(session)
        snap = build_fixture_snapshot().model_dump(mode="json")
        snap["location"]["city"] = "<script>alert(1)</script>"
        await cache.set(snap)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert "<script>alert(1)" not in res.text and "&lt;script&gt;" in res.text


def _forecast_snapshot(now: datetime, kps: list[float]) -> dict:
    snap = build_fixture_snapshot().model_dump(mode="json")
    snap["space_weather"]["kp_forecast"] = [
        {"time_tag": (now + timedelta(hours=3 * i)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "kp": kp}
        for i, kp in enumerate(kps)
    ]
    return snap


class TestForecastWidget:
    NOW = datetime(2026, 9, 19, 12, 0, tzinfo=ZoneInfo("Europe/Helsinki"))

    async def test_renders_bars_and_peak(self):
        html = widget.render_forecast(_forecast_snapshot(self.NOW, [2.0, 5.33, 3.0]), "http://x", now=self.NOW)
        assert html.count("<rect") == 3
        assert "Peak Kp (next 48h)" in html and "5.3 &middot; Sat 15:00" in html
        assert "#fb923c" in html  # kp 5.33 -> orange

    async def test_drops_past_slots_but_keeps_the_one_in_progress(self):
        # Slots at NOW-9h .. NOW+3h with distinct Kp values; only the NOW-3h slot (still in progress) and later survive.
        snap = _forecast_snapshot(self.NOW - timedelta(hours=9), [8.0, 7.0, 6.0, 1.0, 2.0])
        html = widget.render_forecast(snap, "http://x", now=self.NOW)
        assert html.count("<rect") == 3
        assert ">6.0<" in html and ">1.0<" in html and ">2.0<" in html
        assert ">8.0<" not in html and ">7.0<" not in html

    async def test_caps_bar_count(self):
        html = widget.render_forecast(_forecast_snapshot(self.NOW, [3.0] * 40), "http://x", now=self.NOW)
        assert html.count("<rect") == 16

    async def test_empty_forecast_shows_fallback(self):
        html = widget.render_forecast(_forecast_snapshot(self.NOW, []), "http://x", now=self.NOW)
        assert "Kp forecast unavailable" in html and "<rect" not in html

    async def test_bad_time_tag_is_skipped_not_fatal(self):
        snap = _forecast_snapshot(self.NOW, [3.0])
        snap["space_weather"]["kp_forecast"].append({"time_tag": "garbage", "kp": 9.0})
        assert widget.render_forecast(snap, "http://x", now=self.NOW).count("<rect") == 1


class TestWeatherWidget:
    async def test_renders_values(self):
        html = widget.render_weather(build_fixture_snapshot().model_dump(mode="json"), "http://x")
        assert "-8.2" in html and "Feels like -14.5" in html
        assert "35%" in html and "80%" in html and "1005 hPa" in html
        assert "12 km/h W" in html and "10.0 km" in html

    async def test_missing_values_show_na(self):
        snap = build_fixture_snapshot().model_dump(mode="json")
        snap["weather"].update({"temperature_c": None, "wind_speed_kmh": None, "visibility_m": None})
        html = widget.render_weather(snap, "http://x")
        assert html.count("n/a") >= 3

    async def test_compass(self):
        assert [widget._compass(d) for d in (0, 45, 270, 350, None)] == ["N", "NE", "W", "N", ""]


class TestWidgetParam:
    async def _grant(self, session):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        return await service.grant_company(session, EMAIL, 1, ["example.com"])

    async def test_each_widget_type_renders_with_same_csp(self, session, http_client):
        grant = await self._grant(session)
        expected = {"score": "Aurora visibility now", "forecast": "Kp forecast", "weather": "Current weather"}
        for kind, marker in expected.items():
            res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": kind})
            assert res.status_code == 200, kind
            assert marker in res.text
            assert "frame-ancestors https://example.com" in res.headers["content-security-policy"]

    async def test_default_is_score(self, session, http_client):
        grant = await self._grant(session)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert "Aurora visibility now" in res.text

    async def test_unknown_widget_400_but_still_domain_locked(self, session, http_client):
        grant = await self._grant(session)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": "nope"})
        assert res.status_code == 400
        assert "frame-ancestors https://example.com" in res.headers["content-security-policy"]

    async def test_key_check_still_applies_to_other_widgets(self, session, http_client):
        res = await http_client.get("/embed/widget", params={"key": "aik_bad", "widget": "weather"})
        assert res.status_code == 404

    async def test_snippets_cover_every_widget(self):
        for kind in service.WIDGET_SIZES:
            snippet = service.embed_snippet("aik_k", "http://h:8000/", kind)
            assert "http://h:8000/embed/widget?key=aik_k" in snippet
            assert ("widget=" in snippet) == (kind != "score")


def _regional(**overrides):
    points = [
        {"city": "Utsjoki, Finland", "lat": 69.9, "lon": 27.0, "score": 82, "is_dark": True},
        {"city": "Rovaniemi, Finland", "lat": 66.5, "lon": 25.7, "score": 55, "is_dark": True},
        {"city": "Oulu, Finland", "lat": 65.0, "lon": 25.5, "score": 30, "is_dark": True},
        {"city": "Helsinki, Finland", "lat": 60.17, "lon": 24.94, "score": 0, "is_dark": False},
    ]
    return {"generated_at": datetime.now(UTC).isoformat(), "kp": 4.3, "points": points, **overrides}


def _forecast(base, offsets=(3, 6, 24), **extra):
    """Forecast cache payload shaped like RegionalAuroraForecast.model_dump(mode='json')."""
    snaps = [
        {
            "hours_ahead": h,
            "generated_at": base,
            "kp": 5.0,
            "is_approximate": True,
            "points": [{"city": "Utsjoki, Finland", "lat": 69.9, "lon": 27.0, "score": 10 + h, "is_dark": h != 3}],
        }
        for h in offsets
    ]
    return {"generated_at": base, "snapshots": snaps, **extra}


def _map_json(html):
    return json.loads(re.search(r'id="map-data">(.*?)</script>', html, re.S).group(1))


class TestMapWidget:
    async def test_renders_leaflet_page_with_inlined_data_and_best_spot(self):
        html = widget.render_map(_regional(), "http://x")
        assert "Best right now" in html and "<b>Utsjoki</b>" in html and "score 82" in html
        assert '<div id="map"' in html
        assert "/embed/assets/leaflet.js" in html and "/embed/assets/map.js" in html and "/embed/assets/leaflet.css" in html
        assert "cdn" not in html and "unpkg" not in html  # vendored, never a third-party script
        points = _map_json(html)["slots"][0]["points"]
        assert points[0]["city"] == "Utsjoki, Finland" and len(points) == 4
        assert points[3]["is_dark"] is False
        assert "Powered by Aurora Finder" in html

    async def test_data_block_cannot_be_closed_early(self):
        data = _regional()
        data["points"][0]["city"] = "</script><script>alert(1)</script>"
        html = widget.render_map(data, "http://x")
        assert html.count("</script>") == 3  # data block + the two script tags, nothing injected
        assert _map_json(html)["slots"][0]["points"][0]["city"] == "</script><script>alert(1)</script>"

    async def test_city_in_best_spot_header_is_escaped(self):
        data = _regional()
        data["points"][0]["city"] = "<img src=x onerror=alert(1)>, Finland"
        assert "<img" not in widget.render_map(data, "http://x").split('id="map-data"')[0]

    async def test_no_points_shows_fallback(self):
        assert "warming up" in widget.render_map(_regional(points=[]), "http://x")

    async def test_endpoint_serves_map_with_map_csp(self, session, http_client):
        await regional_cache.set(_regional())
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": "map"})
        assert res.status_code == 200 and 'id="map"' in res.text
        csp = res.headers["content-security-policy"]
        assert "frame-ancestors https://example.com" in csp  # domain lock unchanged
        assert "script-src 'self'" in csp and "img-src https://*.tile.openstreetmap.org" in csp
        assert "unsafe-inline" not in csp.split("style-src")[0]  # no inline script allowed
        assert res.headers["referrer-policy"] == "strict-origin"
        assert grant.raw_key not in res.text

    async def test_other_widgets_keep_the_strict_csp(self, session, http_client):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": "weather"})
        csp = res.headers["content-security-policy"]
        assert "script-src" not in csp and "img-src" not in csp
        assert res.headers["referrer-policy"] == "no-referrer"

    async def test_endpoint_503_when_regional_data_not_ready(self, session, http_client):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))  # dashboard data alone isn't enough
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": "map"})
        assert res.status_code == 503 and "warming up" in res.text
        assert "script-src" not in res.headers["content-security-policy"]  # error page stays strict

    async def test_map_needs_a_valid_key(self, http_client):
        await regional_cache.set(_regional())
        assert (await http_client.get("/embed/widget", params={"key": "aik_bad", "widget": "map"})).status_code == 404

    async def test_assets_are_served_with_correct_types(self, http_client):
        for name, kind in (("leaflet.js", "javascript"), ("map.js", "javascript"), ("leaflet.css", "css")):
            res = await http_client.get(f"/embed/assets/{name}")
            assert res.status_code == 200 and kind in res.headers["content-type"], name
        assert "Leaflet 1.9.4" in (await http_client.get("/embed/assets/leaflet.js")).text[:200]

    async def test_asset_route_is_an_allowlist_not_a_file_server(self, http_client):
        for name in ("LEAFLET_LICENSE", "..%2Frouter.py", "nope.js", "__init__.py"):
            assert (await http_client.get(f"/embed/assets/{name}")).status_code == 404, name

    async def test_slots_follow_the_dashboard_time_slots(self):
        regional = _regional(generated_at="2026-09-19T17:14:00+00:00")  # 20:14 in Helsinki (EEST)
        html = widget.render_map(regional, "http://x", _forecast(regional["generated_at"], offsets=(24, 3, 6)))
        slots = _map_json(html)["slots"]
        assert [s["hours"] for s in slots] == [0, 3, 6, 24]  # live first, then ascending
        assert [s["label"] for s in slots] == ["20:14", "23:14", "02:14", "20:14"]  # base + offset, Helsinki time
        assert [s["approx"] for s in slots] == [False, True, True, True]
        assert slots[1]["points"][0]["score"] == 13 and slots[1]["points"][0]["is_dark"] is False

    async def test_no_forecast_means_only_the_live_slot(self):
        for forecast in (None, {"generated_at": "x", "snapshots": []}):
            slots = _map_json(widget.render_map(_regional(), "http://x", forecast))["slots"]
            assert [s["hours"] for s in slots] == [0]

    async def test_forecast_hour_zero_is_ignored_and_empty_snapshots_dropped(self):
        regional = _regional()
        forecast = _forecast(regional["generated_at"], offsets=(0, 3))
        forecast["snapshots"].append({"hours_ahead": 6, "generated_at": regional["generated_at"], "is_approximate": True, "points": []})
        slots = _map_json(widget.render_map(regional, "http://x", forecast))["slots"]
        assert [s["hours"] for s in slots] == [0, 3]  # live map is authoritative for "now"
        assert slots[0]["points"][0]["score"] == 82

    async def test_endpoint_includes_forecast_when_cached_and_works_without(self, session, http_client):
        regional = _regional()
        await regional_cache.set(regional)
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        params = {"key": grant.raw_key, "widget": "map"}
        assert len(_map_json((await http_client.get("/embed/widget", params=params)).text)["slots"]) == 1
        await regional_forecast_cache.set(_forecast(regional["generated_at"]))
        res = await http_client.get("/embed/widget", params=params)
        assert res.status_code == 200 and [s["hours"] for s in _map_json(res.text)["slots"]] == [0, 3, 6, 24]

    async def test_asset_urls_are_versioned_by_content(self, http_client):
        html = widget.render_map(_regional(), "http://x")
        urls = re.findall(r'(?:src|href)="(/embed/assets/[\w.]+\?v=[0-9a-f]{10})"', html)
        assert sorted(u.split("?")[0] for u in urls) == ["/embed/assets/leaflet.css", "/embed/assets/leaflet.js", "/embed/assets/map.js"]
        # the query is only a cache-buster: the versioned URL still serves the file
        assert (await http_client.get(urls[0])).status_code == 200
        assert widget.asset_url("map.js") == widget.asset_url("map.js")  # stable while the file is unchanged
