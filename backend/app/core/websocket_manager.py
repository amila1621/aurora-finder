import asyncio
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Tracks connected dashboard WebSocket clients (with their tier) and broadcasts
    tier-appropriate snapshots to each.

    Tier is resolved once at connect time and held for the connection's lifetime — if a
    pass expires mid-connection, that tab keeps receiving premium payloads until it
    reconnects. Acceptable at day-granularity pass lengths; not worth live re-validation.
    """

    def __init__(self) -> None:
        self._connections: dict[WebSocket, str] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, tier: str) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[websocket] = tier

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.pop(websocket, None)

    async def broadcast(self, *, premium_message: str, free_message: str) -> None:
        async with self._lock:
            connections = list(self._connections.items())
        dead: list[WebSocket] = []
        for ws, tier in connections:
            message = premium_message if tier == "premium" else free_message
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
