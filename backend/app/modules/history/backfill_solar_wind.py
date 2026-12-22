"""Rewrite stored solar wind readings from NOAA's active spacecraft. Run inside the backend container:

    docker compose exec backend python -m app.modules.history.backfill_solar_wind           # dry run
    docker compose exec backend python -m app.modules.history.backfill_solar_wind --apply

Until 2026-12-22 the tick took readings from whichever spacecraft NOAA listed first. NOAA's feed holds only
the last 24 hours, so only rows that recent can be corrected; older ones are left alone. Scores are left as
they were shown at the time. Safe to run twice.
"""

import argparse
import asyncio
from bisect import bisect_right
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select

from app.core.db import async_session_factory, dispose_engine
from app.modules.history.models import Snapshot
from app.modules.space_weather.client import (
    SOLAR_WIND_MAG_URL,
    SOLAR_WIND_PLASMA_URL,
    summarize_mag,
    summarize_plasma,
)

# Enough feed before each snapshot for the averaging window and the active-spacecraft lag check.
_LOOKBACK = timedelta(minutes=25)


class _Feed:
    def __init__(self, rows: list[dict]):
        timed = sorted(((datetime.fromisoformat(r["time_tag"]).replace(tzinfo=UTC), r) for r in rows), key=lambda t: t[0])
        self.times = [t for t, _ in timed]
        self.rows = [r for _, r in timed]

    def before(self, at: datetime) -> list[dict]:
        """What the feed held at `at`; empty when it doesn't reach back far enough to tell."""
        start = at - _LOOKBACK
        if not self.times or self.times[0] > start:
            return []
        return self.rows[bisect_right(self.times, start) : bisect_right(self.times, at)]


def corrected_values(mag: _Feed, plasma: _Feed, at: datetime) -> dict | None:
    m, p = summarize_mag(mag.before(at)), summarize_plasma(plasma.before(at))
    return {**m, **p} if m and p else None


async def backfill(session, mag_rows: list[dict], plasma_rows: list[dict], apply: bool) -> dict:
    mag, plasma = _Feed(mag_rows), _Feed(plasma_rows)
    since = max(mag.times[0], plasma.times[0]) + _LOOKBACK
    result = await session.execute(select(Snapshot).where(Snapshot.captured_at >= since).order_by(Snapshot.captured_at))
    stats = {"since": since, "rows": 0, "corrected": 0, "sign_flips": 0, "max_bz_change": 0.0}
    for row in result.scalars():
        stats["rows"] += 1
        new = corrected_values(mag, plasma, row.captured_at)
        if new is None:
            continue
        stats["corrected"] += 1
        if row.bz_gsm is not None:
            old = float(row.bz_gsm)
            stats["sign_flips"] += (old < 0) != (new["bz"] < 0)
            stats["max_bz_change"] = max(stats["max_bz_change"], abs(old - new["bz"]))
        row.bz_gsm, row.bt = new["bz"], new["bt"]
        row.solar_wind_speed_kms = new["speed"]
        row.solar_wind_density = new["density"]
        row.solar_wind_temperature_k = new["temperature"]
        space_weather = row.raw["space_weather"]
        solar_wind = {**space_weather["solar_wind"], **new}
        row.raw = {**row.raw, "space_weather": {**space_weather, "solar_wind": solar_wind}}
    if apply:
        await session.commit()
    else:
        await session.rollback()
    return stats


async def _main(apply: bool) -> None:
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            mag, plasma = await asyncio.gather(client.get(SOLAR_WIND_MAG_URL), client.get(SOLAR_WIND_PLASMA_URL))
        mag.raise_for_status()
        plasma.raise_for_status()
        async with async_session_factory() as session:
            print("applied" if apply else "dry run", await backfill(session, mag.json(), plasma.json(), apply))
    finally:
        await dispose_engine()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the changes (default: only report them)")
    asyncio.run(_main(parser.parse_args().apply))
