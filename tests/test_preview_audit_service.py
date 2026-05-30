"""
tests/test_preview_audit_service.py
===================================
Evre 9E – PreviewAuditService birim testleri.

SECURITY GUARANTEES:
- TOKEN VALUE IS NEVER STORED OR RETURNED.
- FRAME / IMAGE / VIDEO / BASE64 IS NEVER STORED OR RETURNED.
- session_id is masked.
- client_host is masked.
"""

from __future__ import annotations

import pytest
from app.services.preview_audit_service import PreviewAuditService, PreviewAuditEvent


class TestPreviewAuditService:
    def test_record_event_creates_audit_event(self) -> None:
        svc = PreviewAuditService()
        event = svc.record_event(
            request_type="session_create",
            decision="allow",
            reason="handshake_ok",
            client_host="127.0.0.1",
            token_present=True,
            operator_consent=True,
            preview_enabled=True,
            stream_allowed=True,
            session_id="some-session-token-random-value",
        )

        assert isinstance(event, PreviewAuditEvent)
        assert event.audit_id is not None
        assert event.request_type == "session_create"
        assert event.decision == "allow"
        assert event.reason == "handshake_ok"
        assert event.local_client is True
        assert event.token_present is True
        assert event.operator_consent is True
        assert event.preview_enabled is True
        assert event.stream_allowed is True
        
        # Security masking tests
        assert event.session_id_masked == "some-ses…"
        assert event.client_host_masked == "local"
        
        # Ensure raw values are not saved anywhere
        assert "some-session-token-random-value" not in str(event)
        assert "127.0.0.1" not in str(event)

    def test_list_recent_respects_limit(self) -> None:
        svc = PreviewAuditService(max_events=10)
        for i in range(5):
            svc.record_event(
                request_type="handshake",
                decision="deny",
                reason=f"reason_{i}",
                client_host="127.0.0.1",
            )
        
        recent = svc.list_recent(limit=3)
        assert len(recent) == 3
        # Check order is chronologically sorted (most recent last)
        assert recent[0]["reason"] == "reason_2"
        assert recent[1]["reason"] == "reason_3"
        assert recent[2]["reason"] == "reason_4"

    def test_circular_buffer_capacity(self) -> None:
        # Create service with low cap
        svc = PreviewAuditService(max_events=5)
        for i in range(10):
            svc.record_event(
                request_type="handshake",
                decision="allow",
                reason=f"event_{i}",
                client_host="127.0.0.1",
            )
        
        assert svc.event_count() == 5
        recent = svc.list_recent(limit=10)
        assert len(recent) == 5
        # The oldest (0-4) should be discarded, keeping 5-9
        assert recent[0]["reason"] == "event_5"
        assert recent[4]["reason"] == "event_9"

    def test_clear_removes_all_events(self) -> None:
        svc = PreviewAuditService()
        svc.record_event(request_type="handshake", decision="allow", reason="ok")
        svc.record_event(request_type="handshake", decision="allow", reason="ok")
        
        assert svc.event_count() == 2
        removed = svc.clear()
        assert removed == 2
        assert svc.event_count() == 0
        assert len(svc.list_recent()) == 0

    def test_non_local_client_masking(self) -> None:
        svc = PreviewAuditService()
        event = svc.record_event(
            request_type="handshake",
            decision="deny",
            reason="non_local",
            client_host="192.168.1.50",
        )
        assert event.local_client is False
        assert event.client_host_masked == "non-local"
        assert "192.168.1.50" not in str(event)
