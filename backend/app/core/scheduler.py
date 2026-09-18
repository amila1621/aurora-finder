import asyncio
import logging
from collections.abc import Awaitable, Callable

logger = logging.getLogger(__name__)

TickFn = Callable[[], Awaitable[None]]


class SnapshotScheduler:
    """Runs `tick_fn` on a fixed interval for the life of the app.

    One recurring job -> a plain asyncio loop, not APScheduler. If a second,
    differently-scheduled job is ever needed, that's the point to swap to
    APScheduler's AsyncIOScheduler instead of adding a second ad-hoc loop here.
    """

    def __init__(self, tick_fn: TickFn, interval_seconds: int) -> None:
        self._tick_fn = tick_fn
        self._interval_seconds = interval_seconds
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run(self) -> None:
        while True:
            try:
                await self._tick_fn()
            except Exception:
                logger.exception("Snapshot scheduler tick failed")
            await asyncio.sleep(self._interval_seconds)
