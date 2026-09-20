"""Webcams shown on the dashboard, verified against their sources on 2026-09-20.

Two kinds:

- `"image"` — a direct, periodically refreshed JPEG/PNG from an observatory. These are fetched every tick and
  analyzed by `analyzer.py`; the frontend also shows the same URL as the card preview.
- `"iframe"` — a YouTube live embed. Display-only: there is no raw frame to analyze, so the vision pipeline
  skips them (see `service.py`) and the frontend renders them itself.

`lat`/`lon` are the camera's own position. For image cameras they gate analysis to when it is actually dark
there (see `service.py`); for every entry they place the pin on the regional map. The frontend mirrors this list
in `frontend/src/config/webcams.js` (display names, credit lines) — keep the ids in sync.

Provenance: the image URLs come from SpaceWeatherLive's webcam directory, the observatories' own pages
(SGO Sodankylä, IRF Kiruna, UiT Skibotn) and answered 200 with fresh timestamps when checked. Embed ids were
confirmed via YouTube oEmbed / the channel's live page; the Utsjoki and Rovaniemi channels are what
aurorawebcams.com embeds for those towns, and their coordinates are that directory's. YouTube streams can end at
any time — if one goes dark, replace or drop the entry rather than leaving it. Image feeds are third-party
data, so check each operator's usage terms before raising the polling rate.
"""

WEBCAMS: list[dict] = [
    # --- Display-only live streams (YouTube) ---
    {
        "id": "rovaniemi-apukka",
        "name": "Rovaniemi (Apukka Resort)",
        "type": "iframe",
        "url": "https://www.youtube.com/embed/live_stream?channel=UC41lTeDc5XoWjVVfyZW7shA",
        "lat": 66.58,
        "lon": 26.01,
    },
    {
        "id": "levi-north",
        "name": "Levi, north view",
        "type": "iframe",
        "url": "https://www.youtube.com/embed/rKfecmmzzw0",
        "lat": 67.82,
        "lon": 24.86,
    },
    {
        "id": "levi-igloos",
        "name": "Levi Igloos",
        "type": "iframe",
        "url": "https://www.youtube.com/embed/NkmU8SFjuIY",
        "lat": 67.80,
        "lon": 24.80,
    },
    {
        "id": "kilpisjarvi-north",
        "name": "Kilpisjärvi, north view",
        "type": "iframe",
        "url": "https://www.youtube.com/embed/ccTVAhJU5lg",
        "lat": 69.05,
        "lon": 20.80,
    },
    {
        "id": "utsjoki",
        "name": "Utsjoki",
        "type": "iframe",
        "url": "https://www.youtube.com/embed/live_stream?channel=UC7sG1cQ5TFIJarNQa2SSfGw",
        "lat": 69.94,
        "lon": 27.21,
    },
    {
        "id": "posio",
        "name": "Posio",
        "type": "iframe",
        "url": "https://www.youtube.com/embed/iOmco6eIa-0",
        "lat": 66.10,
        "lon": 28.14,
    },
    # --- All-sky image feeds (fetched and analyzed every tick) ---
    {
        "id": "sodankyla-allsky",
        "name": "Sodankylä (All-Sky)",
        "type": "image",
        "url": "https://www.sgo.fi/Data/RealTime/Kuvat/UCL.jpg",
        "lat": 67.37,
        "lon": 26.63,
    },
    {
        "id": "kiruna-allsky",
        "name": "Kiruna (All-Sky)",
        "type": "image",
        "url": "https://www.irf.se/alis/allsky/krn/latest_medium.jpeg",
        "lat": 67.84,
        "lon": 20.41,
    },
    {
        "id": "skibotn-allsky",
        "name": "Skibotn (All-Sky)",
        "type": "image",
        "url": "https://fox.phys.uit.no/ASC/Latest_ASC01.png",
        "lat": 69.35,
        "lon": 20.36,
    },
]
