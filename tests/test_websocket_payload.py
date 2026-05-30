"""
Evre 6: WebSocket payload metadata-only testleri.

- broadcast_event helper'ı doğru payload yapısı üretmeli.
- Payload frame / image / video / base64 / snapshot / stream içermemeli.
- /ws/events bağlantısı connected mesajı ile başlamalı.
- Payload sadece beklenen metadata alanlarını içermeli.
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

from app.api.websocket import broadcast_event, manager
from app.main import create_app
from app.models.schemas import QueueItem, QueueSnapshot, RaiseEventMetadata


# ─────────────────────────────────────────────────────────────────────────────
# Yardımcı fikstürler
# ─────────────────────────────────────────────────────────────────────────────


def _make_event(
    zone_id: str = "seat-a1",
    event_type: str = "raise_confirmed",
    source: str = "mock",
) -> RaiseEventMetadata:
    return RaiseEventMetadata(
        zone_id=zone_id,
        event_type=event_type,
        source=source,
    )


def _make_queue(count: int = 1) -> QueueSnapshot:
    items = [
        QueueItem(
            zone_id=f"seat-a{i+1}",
            state="ACTIVE_REQUEST",
            raise_count=1,
            duration_ms=0,
            confidence=0.9,
            priority_rank=i + 1,
        )
        for i in range(count)
    ]
    return QueueSnapshot(items=items, count=count)


# ─────────────────────────────────────────────────────────────────────────────
# broadcast_event payload yapısı
# ─────────────────────────────────────────────────────────────────────────────


FORBIDDEN_FIELDS = {"frame", "image", "base64", "snapshot", "stream", "video", "token", "session_id"}


def _flatten_keys(obj: object, _seen: set | None = None) -> set[str]:
    """JSON nesnesi içindeki tüm key'leri (yinelemeli) döner."""
    if _seen is None:
        _seen = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            _seen.add(k)
            _flatten_keys(v, _seen)
    elif isinstance(obj, list):
        for item in obj:
            _flatten_keys(item, _seen)
    return _seen


def _build_broadcast_payload(
    event: RaiseEventMetadata,
    queue: QueueSnapshot | None,
    source: str,
) -> dict:
    """broadcast_event'in ürettiği payload'ı senkron olarak döner."""
    captured: list[dict] = []

    class CapturingSocket:
        async def send_json(self, payload: dict) -> None:
            captured.append(payload)

    sock = CapturingSocket()
    manager._connections.add(sock)  # type: ignore[attr-defined]

    async def _run():
        from app.main import create_app as _ca
        app = _ca()
        await broadcast_event(app, event, queue=queue, source=source)

    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_run())
    finally:
        loop.close()
        manager._connections.discard(sock)  # type: ignore[attr-defined]

    return captured[0] if captured else {}



class TestBroadcastPayloadStructure:
    def test_payload_has_type_field(self) -> None:
        ev = _make_event()
        payload = _build_broadcast_payload(ev, None, "mock")
        assert payload.get("type") == "event_update"

    def test_payload_has_source_field(self) -> None:
        ev = _make_event()
        payload = _build_broadcast_payload(ev, None, "test_source")
        assert payload.get("source") == "test_source"

    def test_payload_has_event_field(self) -> None:
        ev = _make_event()
        payload = _build_broadcast_payload(ev, None, "mock")
        assert "event" in payload
        assert isinstance(payload["event"], dict)

    def test_payload_has_queue_field(self) -> None:
        ev = _make_event()
        q  = _make_queue(count=1)
        payload = _build_broadcast_payload(ev, q, "mock")
        assert "queue" in payload
        assert isinstance(payload["queue"], dict)

    def test_payload_queue_count_correct(self) -> None:
        ev = _make_event()
        q  = _make_queue(count=2)
        payload = _build_broadcast_payload(ev, q, "mock")
        assert payload["queue"]["count"] == 2

    def test_payload_queue_items_is_list(self) -> None:
        ev = _make_event()
        q  = _make_queue(count=1)
        payload = _build_broadcast_payload(ev, q, "mock")
        assert isinstance(payload["queue"]["items"], list)

    def test_payload_without_queue_has_empty_items(self) -> None:
        ev = _make_event()
        payload = _build_broadcast_payload(ev, None, "mock")
        assert payload["queue"]["count"] == 0
        assert payload["queue"]["items"] == []


class TestBroadcastPayloadPrivacy:
    """Payload metadata-only olmalı; medya alanı içermemeli."""

    def test_payload_contains_no_forbidden_fields(self) -> None:
        ev = _make_event()
        q  = _make_queue(count=1)
        payload = _build_broadcast_payload(ev, q, "mock")
        keys = _flatten_keys(payload)
        found = keys & FORBIDDEN_FIELDS
        assert not found, (
            f"WebSocket payload contains forbidden field(s): {found}"
        )

    def test_event_subpayload_has_zone_id(self) -> None:
        ev = _make_event(zone_id="seat-b2")
        payload = _build_broadcast_payload(ev, None, "mock")
        assert payload["event"]["zone_id"] == "seat-b2"

    def test_event_subpayload_has_event_type(self) -> None:
        ev = _make_event(event_type="raise_confirmed")
        payload = _build_broadcast_payload(ev, None, "mock")
        assert payload["event"]["event_type"] == "raise_confirmed"

    def test_event_subpayload_has_no_raw_media_values(self) -> None:
        ev = _make_event()
        payload = _build_broadcast_payload(ev, None, "mock")
        # Değerlerde de base64 / data-url gibi şeyler olmamalı
        all_values_str = str(payload)
        for token in ("data:image", "data:video", "base64,"):
            assert token not in all_values_str, (
                f"Payload value contains forbidden token: {token!r}"
            )


# ─────────────────────────────────────────────────────────────────────────────
# /ws/events endpoint – bağlantı açılış mesajı
# ─────────────────────────────────────────────────────────────────────────────


class TestWebSocketEndpoint:
    def test_ws_events_sends_connected_message(self) -> None:
        with TestClient(create_app()) as client:
            with client.websocket_connect("/ws/events") as ws:
                data = ws.receive_json()
                assert data["type"] == "connected"

    def test_ws_connected_message_contains_privacy_mode(self) -> None:
        with TestClient(create_app()) as client:
            with client.websocket_connect("/ws/events") as ws:
                data = ws.receive_json()
                assert "privacy_mode" in data
                assert data["privacy_mode"] == "metadata_only"

    def test_ws_connected_message_has_no_forbidden_fields(self) -> None:
        with TestClient(create_app()) as client:
            with client.websocket_connect("/ws/events") as ws:
                data = ws.receive_json()
                keys = _flatten_keys(data)
                found = keys & FORBIDDEN_FIELDS
                assert not found, (
                    f"WS connected message has forbidden field(s): {found}"
                )

    def test_ws_connected_message_has_message_field(self) -> None:
        with TestClient(create_app()) as client:
            with client.websocket_connect("/ws/events") as ws:
                data = ws.receive_json()
                assert "message" in data
                # Mesajda kişisel veri referansı olmamalı
                msg = data["message"].lower()
                assert "frame" not in msg
                assert "image" not in msg
                assert "video" not in msg


# ─────────────────────────────────────────────────────────────────────────────
# QueueItem / QueueSnapshot model doğrulaması
# ─────────────────────────────────────────────────────────────────────────────


class TestQueueSnapshotModel:
    def test_queue_item_has_no_forbidden_fields(self) -> None:
        item = _make_queue(count=1).items[0]
        serialized = item.model_dump()
        keys = set(serialized.keys())
        found = keys & FORBIDDEN_FIELDS
        assert not found, f"QueueItem contains forbidden field(s): {found}"

    def test_queue_snapshot_serialization_has_no_forbidden_fields(self) -> None:
        snap = _make_queue(count=2)
        serialized = snap.model_dump(mode="json")
        keys = _flatten_keys(serialized)
        found = keys & FORBIDDEN_FIELDS
        assert not found, f"QueueSnapshot serialization has forbidden field(s): {found}"
