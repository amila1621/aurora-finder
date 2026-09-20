"""The fixed set of places a viewer can pick for the dashboard, plus helpers for a browser-supplied
location. Places are the regional map's curated Finnish towns (`regional_aurora/data/places.json`),
so every one has real light-pollution data; a browser location borrows the nearest one's.
"""

import math
import re
import unicodedata

from app.modules.regional_aurora.locations import LOCATIONS

# Grid used to bucket browser coordinates (degrees): about 25 km, so nearby viewers share a cache
# entry and the exact position is never kept.
GRID_DEGREES = 0.25

# Beyond this, "nearest curated place" says nothing about the local sky, so Bortle is an estimate.
NEAREST_PLACE_MAX_KM = 100.0

_EARTH_RADIUS_KM = 6371.0


def place_id(city: str) -> str:
    name = city.split(",")[0]
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


PLACES: dict[str, dict] = {place_id(loc["city"]): loc for loc in LOCATIONS}


def list_places() -> list[dict]:
    """Sorted by name; `name` is the short label, `city` the full one used in snapshots."""
    return sorted(
        (
            {"id": pid, "name": loc["city"].split(",")[0], "city": loc["city"], "lat": loc["lat"], "lon": loc["lon"]}
            for pid, loc in PLACES.items()
        ),
        key=lambda p: p["name"],
    )


def snap_to_grid(lat: float, lon: float) -> tuple[float, float]:
    return round(lat / GRID_DEGREES) * GRID_DEGREES, round(lon / GRID_DEGREES) * GRID_DEGREES


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((phi2 - phi1) / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def nearest_place(lat: float, lon: float) -> tuple[dict, float]:
    return min(
        ((loc, distance_km(lat, lon, loc["lat"], loc["lon"])) for loc in PLACES.values()),
        key=lambda pair: pair[1],
    )
