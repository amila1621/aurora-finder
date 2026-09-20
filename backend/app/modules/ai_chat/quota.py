"""Free-tier quota for POST /api/ai/chat. Pass holders never touch this.

In-memory, rolling 24h window, per-process — it resets on restart/deploy and isn't shared across
workers (prod runs one uvicorn process). That is acceptable for a cost guard on a cheap Haiku call;
it is not an entitlement system. Two limits apply to every free request:

- per client (account id, else client IP) — the fair-use limit users actually see;
- global — a hard ceiling on free-tier spend. Anonymous clients are keyed by IP, and prod trusts a
  client-suppliable X-Forwarded-For (see CLAUDE.md), so the per-client key alone can be dodged.
"""

import time
from dataclasses import dataclass

WINDOW_SECONDS = 24 * 60 * 60


@dataclass(frozen=True)
class QuotaResult:
    allowed: bool
    remaining: int  # messages this client has left in the window (0 when blocked)


class ChatQuota:
    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = {}
        self._global_hits: list[float] = []

    def _recent(self, hits: list[float], now: float) -> list[float]:
        cutoff = now - WINDOW_SECONDS
        return [t for t in hits if t > cutoff]

    def try_consume(self, key: str, per_client_limit: int, global_limit: int) -> QuotaResult:
        """Records one message and returns allowed=True, or records nothing and returns
        allowed=False. Synchronous with no awaits, so check-then-record is atomic on the event loop."""
        now = time.monotonic()
        self._global_hits = self._recent(self._global_hits, now)
        if len(self._global_hits) >= global_limit:
            # Rejected before any per-client entry is created, so spoofed keys can't grow the
            # dict once the global ceiling is hit.
            return QuotaResult(allowed=False, remaining=0)

        hits = self._recent(self._hits.get(key, []), now)
        if len(hits) >= per_client_limit:
            self._hits[key] = hits
            return QuotaResult(allowed=False, remaining=0)

        hits.append(now)
        self._hits[key] = hits
        self._global_hits.append(now)
        return QuotaResult(allowed=True, remaining=per_client_limit - len(hits))

    def reset(self) -> None:
        self._hits.clear()
        self._global_hits.clear()


chat_quota = ChatQuota()
