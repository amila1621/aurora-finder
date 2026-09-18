"""Loads the (optional) light-pollution data curated by
`scripts/build_light_pollution.py` from a VIIRS nighttime-lights composite it
fetches automatically (small, no-login download — see that script's
docstring for the source and why it's not read at runtime here).

Returns an empty mapping if the script hasn't been run yet, so this factor
degrades to "unknown" (see `site_score.py`) rather than blocking the other
two factors or crashing the tick.
"""

import json
import pathlib

_DATA_PATH = pathlib.Path(__file__).parent / "data" / "light_pollution.json"


def _load_light_pollution() -> dict[str, float]:
    if not _DATA_PATH.exists():
        return {}
    raw = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    return {city: entry["light_pollution"] for city, entry in raw.items()}


LIGHT_POLLUTION: dict[str, float] = _load_light_pollution()
