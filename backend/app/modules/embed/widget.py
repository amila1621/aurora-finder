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
.foot a{color:#a78bfa;text-decoration:none}.msg{padding:24px 8px;text-align:center;color:#d1d5db;font-size:14px}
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


def render_message(text: str) -> str:
    return _page(f'<div class="msg">{escape(text)}</div>', refresh_seconds=300)


def render_widget(snapshot: dict, powered_by_url: str) -> str:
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
<div class="foot"><span>Updated {_clock(snapshot.get("generated_at"))}</span>
<a href="{escape(powered_by_url, quote=True)}" target="_blank" rel="noopener noreferrer">Powered by AuroraInt</a></div>
</div>"""
    return _page(body, refresh_seconds=60)
