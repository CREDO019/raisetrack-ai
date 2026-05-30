"""WebSocket channel for anonymous metadata events."""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, WebSocket, WebSocketDisconnect

from app.models.schemas import QueueSnapshot, RaiseEventMetadata


router = APIRouter(tags=["websocket"])


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, payload: dict) -> None:
        disconnected: list[WebSocket] = []
        for websocket in self._connections:
            try:
                await websocket.send_json(payload)
            except Exception:
                disconnected.append(websocket)

        for websocket in disconnected:
            self.disconnect(websocket)


manager = ConnectionManager()


@router.websocket("/ws/events")
async def events_socket(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        await websocket.send_json(
            {
                "type": "connected",
                "privacy_mode": "metadata_only",
                "message": "Only anonymous event metadata is sent on this channel.",
            }
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


async def broadcast_event(
    app: FastAPI,
    event: RaiseEventMetadata,
    queue: QueueSnapshot | None = None,
    source: str = "state_machine",
) -> None:
    queue_payload = {"items": [], "count": 0}
    if queue is not None:
        queue_payload = {
            "items": [item.model_dump(mode="json") for item in queue.items],
            "count": queue.count,
        }

    payload = {
        "type": "event_update",
        "source": source,
        "event": event.model_dump(mode="json"),
        "queue": queue_payload,
    }
    await manager.broadcast(payload)
