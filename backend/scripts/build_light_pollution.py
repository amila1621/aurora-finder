"""One-time data-curation script: samples real light-pollution proxy values
for the regional aurora map's candidate locations from a VIIRS annual
nighttime-lights composite (Earth Observation Group / Colorado School of
Mines data, redistributed via Zenodo — public domain, no login required).

NOT run at backend startup — `light_pollution.py` just reads the committed
JSON this script writes (`app/modules/regional_aurora/data/light_pollution.json`).
Re-run this script if you want to refresh the values against a newer year's
composite (update VIIRS_URL) or after extending `places.json` with more
locations.

Requires `rasterio` — a ONE-TIME LOCAL install for running this script only,
never added to `requirements.txt` since the app never reads GeoTIFFs at
runtime:

    pip install rasterio

Usage:
    python scripts/build_light_pollution.py

Source: https://zenodo.org/records/17294744 (VNL V2.1, 500m resolution,
EPSG:4326, ~64MB, relative 0-2000 radiance scale). Deliberately NOT the
World Atlas of Artificial Night Sky Brightness (Falchi et al.) — that
dataset models a different physical quantity (mcd/m² sky brightness) and is
gated behind a manual 2.9GB request form, impractical to fetch
automatically. This VIIRS composite is raw satellite-measured nighttime
radiance — the dataset most practical light-pollution tools use as a proxy
— and is small enough to fetch on every run with no manual step. Verified:
sampling all 30 candidate locations correctly ranks Rovaniemi (pop. 65k,
value 131) brightest and small villages like Simo/Pyhäjärvi (value 5)
darkest.
"""

import json
import math
import pathlib

import httpx

VIIRS_URL = (
    "https://zenodo.org/records/17294744/files/"
    "nightlights.average_viirs.v21_m_500m_s_20240101_20241231_go_epsg4326_v20250904.tif"
    "?download=1"
)
LOCATIONS_PATH = pathlib.Path(__file__).parent.parent / "app/modules/regional_aurora/data/places.json"
OUTPUT_PATH = pathlib.Path(__file__).parent.parent / "app/modules/regional_aurora/data/light_pollution.json"


def fetch_geotiff_bytes() -> bytes:
    resp = httpx.get(VIIRS_URL, timeout=120.0, follow_redirects=True)
    resp.raise_for_status()
    return resp.content


def sample_brightness(tiff_bytes: bytes, locations: list[dict]) -> list[float]:
    import rasterio  # local import: only needed when this script actually runs

    with rasterio.MemoryFile(tiff_bytes) as memfile, memfile.open() as dataset:
        coords = [(loc["lon"], loc["lat"]) for loc in locations]
        return [float(value[0]) for value in dataset.sample(coords)]


def normalize(values: list[float]) -> list[float]:
    """Log + min-max normalize across OUR OWN candidate set (not absolute
    astronomical thresholds — there's no universally-cited radiance -> Bortle
    conversion table worth hardcoding here). 0 = darkest of our 30 locations,
    1 = brightest. Good enough for ranking these specific candidates against
    each other, which is the only thing this feature needs."""
    log_values = [math.log10(max(v, 1e-6)) for v in values]
    lo, hi = min(log_values), max(log_values)
    if hi == lo:
        return [0.5 for _ in log_values]
    return [(v - lo) / (hi - lo) for v in log_values]


def main() -> None:
    locations = json.loads(LOCATIONS_PATH.read_text(encoding="utf-8"))

    print(f"Downloading VIIRS nighttime lights composite (~64MB) from {VIIRS_URL} ...")
    tiff_bytes = fetch_geotiff_bytes()

    print(f"Sampling {len(locations)} locations ...")
    raw_values = sample_brightness(tiff_bytes, locations)
    normalized = normalize(raw_values)

    result = {
        loc["city"]: {"raw_radiance": raw, "light_pollution": round(norm, 4)}
        for loc, raw, norm in zip(locations, raw_values, normalized)
    }

    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote light pollution data for {len(result)} locations to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
