"""Hourly job that keeps the `snapshots` table from growing forever."""

import logging
from datetime import UTC, datetime, timedelta

from app.core.config import settings
from app.core.db import async_session_factory
from app.modules.history import repository

logger = logging.getLogger(__name__)

CLEANUP_INTERVAL_SECONDS = 3600
# A tick that starts just before the hour is saved just after it; wait so its row is included.
_SETTLE_TIME = timedelta(minutes=10)


async def clean_up_history() -> None:
    """Roll finished hours up into `snapshots_hourly`, then delete raw rows past the retention period.

    Catches up on any backlog, so a missed run needs no special handling."""
    async with async_session_factory() as session:
        hours = await repository.hours_to_roll_up(session, before=datetime.now(UTC) - _SETTLE_TIME)
        for hour in hours:
            await repository.rollup_hour(session, hour)
        deleted = await repository.prune_raw_older_than(session, settings.HISTORY_RAW_RETENTION_DAYS)
    logger.info("history cleanup: %d hours rolled up, %d raw rows deleted", len(hours), deleted)
