import asyncio
import logging
from datetime import UTC, datetime

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Tracks connected dashboard WebSocket clients (with their tier) and broadcasts
    tier-appropriate snapshots to each.

    Tier is resolved once at connect time and held for the connection's lifetime — if a
    pass expires mid-connection, that tab keeps receiving premium payloads until it
    reconnects. Acceptable at day-granularity pass lengths; not worth live re-validation.

    A free connection opened with a premium preview ticket also carries `preview_until`: it gets
    premium payloads until then and free ones after, without needing to reconnect.
    """

    def __init__(self) -> None:
        self._connections: dict[WebSocket, tuple[str, datetime | None]] = {}
        self._lock = asyncio.Lock()

    @staticmethod
    def sees_premium(tier: str, preview_until: datetime | None) -> bool:
        return tier == "premium" or (preview_until is not None and datetime.now(UTC) < preview_until)

    async def connect(self, websocket: WebSocket, tier: str, preview_until: datetime | None = None) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[websocket] = (tier, preview_until)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.pop(websocket, None)

    async def broadcast(self, *, premium_message: str, free_message: str) -> None:
        async with self._lock:
            connections = list(self._connections.items())
        dead: list[WebSocket] = []
        for ws, (tier, preview_until) in connections:
            message = premium_message if self.sees_premium(tier, preview_until) else free_message
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.pop(ws, None)

    @property
    def connection_count(self) -> int:
        return len(self._connections)


manager = ConnectionManager()
