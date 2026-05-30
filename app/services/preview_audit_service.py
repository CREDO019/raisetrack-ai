"""Preview audit service for Evre 9E.

Memory-only, metadata-only audit of preview access decisions.
Development/demo use only — NOT a production logging solution.

SECURITY GUARANTEES:
- TOKEN VALUE IS NEVER STORED.
- FRAME / IMAGE / VIDEO / BASE64 IS NEVER STORED.
- session_id is stored masked (first 8 chars + ellipsis).
- client_host is normalized to 'local' or 'non-local' only.
- Full IP address is never stored.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Literal

# Localhost variations treated as "local"
_LOCAL_HOSTS: frozenset[str] = frozenset(
    {"127.0.0.1", "::1", "localhost", "testclient"}
)


@dataclass(frozen=True)
class PreviewAuditEvent:
    """Immutable preview access audit event.

    TOKEN VALUE IS NEVER STORED.
    FRAME / IMAGE / VIDEO / BASE64 IS NEVER STORED.
    session_id is masked (first 8 chars + ellipsis).
    client_host is normalized to 'local' or 'non-local'.
    """

    audit_id: str
    created_at: float                        # time.monotonic()
    request_type: str                        # session_create | session_refresh | session_revoke | mjpeg_access | handshake
    decision: Literal["allow", "deny"]
    reason: str
    local_client: bool
    token_present: bool
    operator_consent: bool
    preview_enabled: bool
    stream_allowed: bool
    session_id_masked: str | None            # first 8 chars + "…", or None
    client_host_masked: str                  # "local" | "non-local"


class PreviewAuditService:
    """Memory-only audit service for preview access decisions.

    Records metadata-only audit events in a bounded circular buffer.
    Development/demo use only.

    SECURITY:
    - TOKEN IS NEVER STORED OR RETURNED.
    - FRAME/IMAGE/VIDEO/BASE64 IS NEVER STORED OR RETURNED.
    - session_id masked to first 8 characters.
    - client_host masked to 'local' or 'non-local'.
    """

    DEFAULT_MAX_EVENTS: int = 200

    def __init__(self, max_events: int = DEFAULT_MAX_EVENTS) -> None:
        self._max_events = max_events
        self._events: list[PreviewAuditEvent] = []
        self._lock = Lock()

    # ── Static helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _mask_session_id(session_id: str | None) -> str | None:
        if not session_id:
            return None
        return session_id[:8] + "\u2026"

    @staticmethod
    def _mask_client_host(client_host: str | None) -> str:
        if client_host in _LOCAL_HOSTS:
            return "local"
        return "non-local"

    # ── Public API ────────────────────────────────────────────────────────────

    def record_event(
        self,
        *,
        request_type: str,
        decision: Literal["allow", "deny"],
        reason: str,
        client_host: str | None = None,
        token_present: bool = False,
        operator_consent: bool = False,
        preview_enabled: bool = False,
        stream_allowed: bool = False,
        session_id: str | None = None,
    ) -> PreviewAuditEvent:
        """Record a preview access decision as a metadata-only audit event.

        TOKEN VALUE IS NEVER PASSED TO OR STORED BY THIS METHOD.
        FRAME/IMAGE/VIDEO/BASE64 IS NEVER PASSED TO OR STORED BY THIS METHOD.

        Parameters
        ----------
        request_type:
            One of: "session_create", "session_refresh", "session_revoke",
            "session_status", "mjpeg_access", "handshake".
        decision:
            "allow" or "deny".
        reason:
            Human-readable gate failure or success reason code.
        client_host:
            Raw client IP — will be normalized to "local"/"non-local".
            The full IP is NEVER stored.
        token_present:
            Boolean flag only — the token value itself is NEVER stored.
        session_id:
            Will be masked to first 8 characters + ellipsis.
        """
        event = PreviewAuditEvent(
            audit_id=secrets.token_hex(8),
            created_at=time.monotonic(),
            request_type=request_type,
            decision=decision,
            reason=reason,
            local_client=self._mask_client_host(client_host) == "local",
            token_present=token_present,
            operator_consent=operator_consent,
            preview_enabled=preview_enabled,
            stream_allowed=stream_allowed,
            session_id_masked=self._mask_session_id(session_id),
            client_host_masked=self._mask_client_host(client_host),
        )
        with self._lock:
            self._events.append(event)
            # Bounded circular buffer — keep only the most recent events
            if len(self._events) > self._max_events:
                self._events = self._events[-self._max_events :]
        return event

    def list_recent(self, limit: int = 20) -> list[dict]:
        """Return the most recent audit events as metadata-only dicts.

        TOKEN IS NEVER INCLUDED.
        FRAME/IMAGE/VIDEO/BASE64 IS NEVER INCLUDED.

        Returns at most ``limit`` events (most recent last).
        """
        with self._lock:
            recent = list(self._events[-limit:])
        return [
            {
                "audit_id": e.audit_id,
                "request_type": e.request_type,
                "decision": e.decision,
                "reason": e.reason,
                "local_client": e.local_client,
                "token_present": e.token_present,
                "operator_consent": e.operator_consent,
                "preview_enabled": e.preview_enabled,
                "stream_allowed": e.stream_allowed,
                "session_id_masked": e.session_id_masked,
                "client_host_masked": e.client_host_masked,
                "privacy_mode": "metadata_only_no_frame_storage",
            }
            for e in recent
        ]

    def clear(self) -> int:
        """Clear all audit events from memory. Returns the count removed."""
        with self._lock:
            count = len(self._events)
            self._events.clear()
        return count

    def event_count(self) -> int:
        """Return the current number of stored audit events."""
        with self._lock:
            return len(self._events)
