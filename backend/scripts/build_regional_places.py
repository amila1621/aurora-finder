"""One-time data-curation script: derives the static, provenance-tracked
place list for the regional aurora map
(`app/modules/regional_aurora/locations.py`) from GeoNames' free per-country
export (https://download.geonames.org/export/dump/).

NOT run at backend startup — `locations.py` just reads the committed JSON
this script writes (`app/modules/regional_aurora/data/places.json`). Re-run
this script (with a different country code + admin1 region codes) to extend
coverage, e.g. to Norway/Sweden later.

Filter rationale: ranking by population excludes real aurora-tourism
villages (Kilpisjärvi pop. 114, Levi pop. 600, etc.) in favor of bigger but
less relevant towns. Instead this keeps, within the given admin1 region(s):
  - every official administrative seat (feature codes PPLA/PPLA2/PPLA3/PPLC)
    — guarantees every municipality is covered regardless of size, and
  - every other named populated place with population > 0 (population == 0
    entries in GeoNames are typically unnamed farm/hamlet clusters, not
    real places tourists would recognize).

Usage:
    python scripts/build_regional_places.py FI 19 --country-name Finland
"""

import argparse
import csv
import io
import json
import pathlib
import zipfile

import httpx

GEONAMES_DUMP_URL = "https://download.geonames.org/export/dump/{cc}.zip"
COLUMNS = [
    "geonameid", "name", "asciiname", "alternatenames", "latitude", "longitude",
    "feature_class", "feature_code", "country_code", "cc2", "admin1", "admin2",
    "admin3", "admin4", "population", "elevation", "dem", "timezone", "moddate",
]
SEAT_CODES = {"PPLA", "PPLA2", "PPLA3", "PPLC"}
OUTPUT_PATH = pathlib.Path(__file__).parent.parent / "app/modules/regional_aurora/data/places.json"


def fetch_rows(country_code: str) -> list[dict]:
    resp = httpx.get(GEONAMES_DUMP_URL.format(cc=country_code), timeout=30.0)
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        text = zf.read(f"{country_code}.txt").decode("utf-8")
    reader = csv.reader(io.StringIO(text), delimiter="\t")
    return [dict(zip(COLUMNS, row)) for row in reader]


def filter_places(rows: list[dict], admin1_codes: set[str]) -> list[dict]:
    kept = []
    for d in rows:
        if d["feature_class"] != "P" or d["admin1"] not in admin1_codes:
            continue
        is_seat = d["feature_code"] in SEAT_CODES
        is_named_village = d["feature_code"] == "PPL" and int(d["population"] or 0) > 0
        if is_seat or is_named_village:
            kept.append(d)
    return kept


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("country_code", help="ISO country code, e.g. FI")
    parser.add_argument("admin1_codes", nargs="+", help="GeoNames admin1 code(s) to include, e.g. 19 for Finnish Lapland")
    parser.add_argument("--country-name", required=True, help="Display name, e.g. Finland")
    args = parser.parse_args()

    rows = fetch_rows(args.country_code)
    kept = filter_places(rows, set(args.admin1_codes))
    if not kept:
        raise SystemExit(f"No places found for {args.country_code} admin1={args.admin1_codes} — check the admin1 code(s).")

    existing = json.loads(OUTPUT_PATH.read_text()) if OUTPUT_PATH.exists() else []
    existing = [p for p in existing if p["country_code"] != args.country_code]  # replace this country's prior entries
    for d in kept:
        existing.append(
            {
                "city": f"{d['name']}, {args.country_name}",
                "lat": float(d["latitude"]),
                "lon": float(d["longitude"]),
                "country_code": args.country_code,
            }
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(kept)} places for {args.country_code} ({len(existing)} total in {OUTPUT_PATH})")


if __name__ == "__main__":
    main()
