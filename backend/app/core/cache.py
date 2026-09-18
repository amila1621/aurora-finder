import asyncio
from typing import Any


class SnapshotCache:
    """Holds the single latest DashboardSnapshot dict, shared across all requests/connections."""

    def __init__(self) -> None:
        self._snapshot: dict[str, Any] | None = None
        self._lock = asyncio.Lock()

    async def set(self, snapshot: dict[str, Any]) -> None:
        async with self._lock:
            self._snapshot = snapshot

    async def get(self) -> dict[str, Any] | None:
        async with self._lock:
            return self._snapshot


cache = SnapshotCache()
regional_cache = SnapshotCache()
# Separate instance from `regional_cache` (not a reshape of it) — keeps the free "now"
# endpoint's cache contract completely untouched. Holds a RegionalAuroraForecast, not a
# RegionalAuroraMap.
regional_forecast_cache = SnapshotCache()
