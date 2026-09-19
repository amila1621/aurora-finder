"""Server-rendered HTML for the embeddable aurora card (no React, no client JS).

Rendered by the backend rather than the SPA so the response can carry a per-key
`frame-ancestors` CSP — a static frontend host can't vary headers per key. Refreshes itself via
`<meta http-equiv="refresh">`. Every interpolated value goes through `html.escape`.
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

_TZ = ZoneInfo("Europe/Helsinki")

_STYLE = """
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:#fff;
background:linear-gradient(135deg,#020617,#3b0764 55%,#020617);min-height:100vh;padding:14px}
.card{max-width:420px;margin:0 auto}.city{font-size:13px;color:#d1d5db;margin:0 0 10px}
.row{display:flex;align-items:center;gap:16px}.ring{position:relative;width:96px;height:96px;flex:none}
.ring b{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:28px}
.ring small{font-size:10px;color:#9ca3af;font-weight:400}.label{font-size:18px;font-weight:700}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}
.tile{background:rgba(30,41,59,.7);border:1px solid rgba(168,85,247,.35);border-radius:10px;padding:8px 10px}
.tile span{display:block;font-size:10px;color:#9ca3af;text-transform:uppercase;letter-spacing:.04em}
.tile strong{font-size:15px}.foot{margin-top:10px;font-size:10px;color:#9ca3af;display:flex;justify-content:space-between}
.foot a{color:#a78bfa;text-decoration:none}.big{font-size:44px;font-weight:700;line-height:1}
.sub{font-size:12px;color:#d1d5db;margin-top:4px}.strip{width:100%;height:auto;display:block;margin-top:6px}
.strip text{fill:#9ca3af;font-size:8px;text-anchor:middle}.strip .v{fill:#e5e7eb}.msg{padding:24px 8px;text-align:center;color:#d1d5db;font-size:14px}
"""


def _score_status(score: int) -> tuple[str, str]:
    if score >= 70:
        return "Excellent", "#4ade80"
    if score >= 45:
        return "Good", "#facc15"
    if score >= 20:
        return "Low", "#fb923c"
    return "Very Low", "#9ca3af"


def _kp_level(kp: float | None) -> str:
    if kp is None:
        return "n/a"
    if kp >= 7:
        return "Storm"
    if kp >= 5:
        return "Strong"
    if kp >= 3:
        return "Moderate"
    return "Quiet"


def _clock(iso: str | None) -> str:
    if not iso:
        return "--:--"
    try:
        return datetime.fromisoformat(iso).astimezone(_TZ).strftime("%H:%M")
    except ValueError:
        return "--:--"


def _page(body: str, refresh_seconds: int) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta http-equiv="refresh" content="{refresh_seconds}">'
        f"<title>Aurora forecast</title><style>{_STYLE}</style></head><body>{body}</body></html>"
    )


def _foot(snapshot: dict, powered_by_url: str) -> str:
    return (
        f'<div class="foot"><span>Updated {_clock(snapshot.get("generated_at"))}</span>'
        f'<a href="{escape(powered_by_url, quote=True)}" target="_blank" rel="noopener noreferrer">'
        "Powered by AuroraInt</a></div>"
    )


def _kp_color(kp: float) -> str:
    if kp >= 7:
        return "#f87171"
    if kp >= 5:
        return "#fb923c"
    if kp >= 3:
        return "#facc15"
    return "#22d3ee"


_COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def _compass(deg: int | float | None) -> str:
    if deg is None:
        return ""
    return _COMPASS[round(float(deg) / 45) % 8]


def _num(value: int | float | None, unit: str, digits: int = 0) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}{unit}"


def render_message(text: str) -> str:
    return _page(f'<div class="msg">{escape(text)}</div>', refresh_seconds=300)


def render_score(snapshot: dict, powered_by_url: str) -> str:
    aurora = snapshot["aurora"]
    score = max(0, min(100, int(aurora["score"])))
    label, color = _score_status(score)
    kp = snapshot["space_weather"]["kp"]["value"]
    window = snapshot["astronomy"]["optimal_viewing_window"]
    cloud = snapshot["weather"].get("cloud_cover_pct")
    circumference = 264  # 2 * pi * r, r = 42
    dash = round(circumference * score / 100)
    window_text = (
        f"{_clock(window.get('start'))}&ndash;{_clock(window.get('end'))}"
        if window.get("start") and window.get("end")
        else "No dark window tonight"
    )
    body = f"""<div class="card">
<p class="city">{escape(snapshot["location"]["city"])}</p>
<div class="row">
<div class="ring"><svg width="96" height="96" viewBox="0 0 96 96" role="img" aria-label="Aurora score {score} of 100">
<circle cx="48" cy="48" r="42" fill="none" stroke="#1e293b" stroke-width="8"/>
<circle cx="48" cy="48" r="42" fill="none" stroke="{color}" stroke-width="8" stroke-linecap="round"
stroke-dasharray="{dash} {circumference}" transform="rotate(-90 48 48)"/></svg>
<b>{score}<small>/ 100</small></b></div>
<div><div class="label" style="color:{color}">{escape(label)}</div><div style="font-size:12px;color:#d1d5db">Aurora visibility now</div></div>
</div>
<div class="grid">
<div class="tile"><span>Kp index</span><strong>{"n/a" if kp is None else f"{kp:.1f}"} &middot; {escape(_kp_level(kp))}</strong></div>
<div class="tile"><span>Cloud cover</span><strong>{"n/a" if cloud is None else f"{int(cloud)}%"}</strong></div>
<div class="tile" style="grid-column:span 2"><span>Best viewing tonight (local)</span><strong>{window_text}</strong></div>
</div>
{_foot(snapshot, powered_by_url)}
</div>"""
    return _page(body, refresh_seconds=60)


_STRIP_W = 320
_STRIP_MAX_BARS = 16
_STRIP_BAR_AREA = 64
_KP_SCALE_MAX = 9


def render_forecast(snapshot: dict, powered_by_url: str, now: datetime | None = None) -> str:
    """Bar strip of the upcoming 3-hourly Kp forecast (Helsinki local time), plus the viewing window."""
    now = now or datetime.now(_TZ)
    points: list[tuple[datetime, float]] = []
    for p in snapshot["space_weather"].get("kp_forecast") or []:
        try:
            t = datetime.fromisoformat(p["time_tag"]).astimezone(_TZ)
        except (ValueError, KeyError):
            continue
        if t.timestamp() >= now.timestamp() - 3 * 3600:  # keep the slot currently in progress
            points.append((t, float(p["kp"])))
    points = sorted(points)[:_STRIP_MAX_BARS]

    window = snapshot["astronomy"]["optimal_viewing_window"]
    window_text = (
        f"{_clock(window.get('start'))}&ndash;{_clock(window.get('end'))}"
        if window.get("start") and window.get("end")
        else "No dark window tonight"
    )

    if points:
        step = _STRIP_W / len(points)
        bars, prev_day = [], None
        for i, (t, kp) in enumerate(points):
            h = max(2.0, min(kp, _KP_SCALE_MAX) / _KP_SCALE_MAX * _STRIP_BAR_AREA)
            x = i * step
            y = 14 + _STRIP_BAR_AREA - h
            bars.append(
                f'<rect x="{x + 2:.1f}" y="{y:.1f}" width="{step - 4:.1f}" height="{h:.1f}" rx="2" fill="{_kp_color(kp)}"/>'
                f'<text class="v" x="{x + step / 2:.1f}" y="{y - 2:.1f}">{kp:.1f}</text>'
            )
            day = t.date()
            label = t.strftime("%a") if day != prev_day else ""
            prev_day = day
            if i % 2 == 0 or label:
                bars.append(f'<text x="{x + step / 2:.1f}" y="{14 + _STRIP_BAR_AREA + 11}" >{t.strftime("%H")}</text>')
            if label:
                bars.append(f'<text x="{x + step / 2:.1f}" y="{14 + _STRIP_BAR_AREA + 21}" style="fill:#c4b5fd">{label}</text>')
        peak_t, peak_kp = max(points, key=lambda tp: tp[1])
        strip = (
            f'<svg class="strip" viewBox="0 0 {_STRIP_W} 110" role="img" aria-label="Kp forecast">{"".join(bars)}</svg>'
        )
        peak = f"{peak_kp:.1f} &middot; {escape(peak_t.strftime('%a %H:%M'))}"
    else:
        strip = '<div class="msg">Kp forecast unavailable right now.</div>'
        peak = "&mdash;"

    body = f"""<div class="card">
<p class="city">{escape(snapshot["location"]["city"])} &middot; Kp forecast (local time)</p>
{strip}
<div class="grid">
<div class="tile"><span>Peak Kp (next 48h)</span><strong>{peak}</strong></div>
<div class="tile"><span>Best viewing tonight</span><strong>{window_text}</strong></div>
</div>
{_foot(snapshot, powered_by_url)}
</div>"""
    return _page(body, refresh_seconds=300)


def render_weather(snapshot: dict, powered_by_url: str) -> str:
    w = snapshot["weather"]
    visibility_km = None if w.get("visibility_m") is None else w["visibility_m"] / 1000
    direction = _compass(w.get("wind_direction_deg"))
    wind = "n/a" if w.get("wind_speed_kmh") is None else f"{w['wind_speed_kmh']:.0f} km/h {direction}".strip()
    body = f"""<div class="card">
<p class="city">{escape(snapshot["location"]["city"])} &middot; Current weather</p>
<div class="big">{_num(w.get("temperature_c"), "&deg;C", 1)}</div>
<div class="sub">Feels like {_num(w.get("feels_like_c"), "&deg;C", 1)}</div>
<div class="grid">
<div class="tile"><span>Cloud cover</span><strong>{_num(w.get("cloud_cover_pct"), "%")}</strong></div>
<div class="tile"><span>Humidity</span><strong>{_num(w.get("humidity_pct"), "%")}</strong></div>
<div class="tile"><span>Wind</span><strong>{escape(wind)}</strong></div>
<div class="tile"><span>Visibility</span><strong>{_num(visibility_km, " km", 1)}</strong></div>
<div class="tile" style="grid-column:span 2"><span>Pressure</span><strong>{_num(w.get("pressure_hpa"), " hPa")}</strong></div>
</div>
{_foot(snapshot, powered_by_url)}
</div>"""
    return _page(body, refresh_seconds=60)


RENDERERS = {"score": render_score, "forecast": render_forecast, "weather": render_weather}
