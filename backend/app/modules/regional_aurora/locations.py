"""Real named places for the regional aurora map, loaded from a static,
provenance-tracked JSON file (`data/places.json`) derived from GeoNames.

Deliberately NOT ranked by population: small aurora-tourism villages
(Kilpisjärvi, Levi, Äkäslompolo...) have low population but are exactly the
places tourists want to see on this map, so a population-size filter would
wrongly exclude them. See `scripts/build_regional_places.py` for the actual
filter (administrative seats + any named populated place) and how to extend
coverage to Norway/Sweden later.

Also deliberately NOT Claude-generated: this project's convention (see
`aurora/ai_enhancer.py`) is that AI is always a bounded layer on top of
deterministic data, never the source of core facts — a hallucinated
coordinate would silently misplace a map pin with no way to catch it.
"""

import json
import pathlib

_DATA_PATH = pathlib.Path(__file__).parent / "data" / "places.json"


def _load_locations() -> list[dict]:
    raw = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    return [{"city": p["city"], "lat": p["lat"], "lon": p["lon"]} for p in raw]


LOCATIONS = _load_locations()
