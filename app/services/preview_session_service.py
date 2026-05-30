"""Preview session ticket service for Evre 9D / 9E.

Short-lived, memory-only session tickets that allow the dashboard
to embed a MJPEG stream URL without exposing the real preview token
in any URL query string.

Evre 9E additions:
- get_session()           — retrieve active session by id
- refresh_session()       — extend TTL of an existing valid session
- remaining_seconds()     — remaining TTL by session_id
- revoke_all_for_client() — bulk revoke all sessions for a client host
- list_active_metadata()  — masked metadata list (no token, no full id)

SECURITY GUARANTEES:
- TOKEN VALUE IS NEVER STORED OR RETURNED BY THIS SERVICE.
- Sessions are memory-only; no disk writes, no database entries.
- Sessions expire after TTL (default 120 seconds).
- Sessions are bound to the client_host that created them.
- A session cannot be used from a different IP than it was created on.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, replace
from threading import Lock

_DEFAULT_TTL_SECONDS: int = 120  # 2 minutes — local calibration only

# Localhost variations treated as "local" in metadata output
_LOCAL_HOSTS: frozenset[str] = frozenset(
    {"127.0.0.1", "::1", "localhost", "testclient"}
)


@dataclass(frozen=True)
class PreviewSession:
    """Immutable snapshot of a preview session ticket.

    TOKEN VALUE IS NEVER STORED HERE.
    Only a random session_id, client binding, and timestamps are kept.
    """

    session_id: str
    client_host: str
    created_at: float   # time.monotonic() — not a wall clock
    expires_at: float   # time.monotonic() + ttl
    revoked: bool = False


class PreviewSessionService:
    """Memory-only preview session ticket manager.

    Evre 9D flow:
        1. Client calls POST /media-preview/session (token via header).
        2. All access gates pass -> create_session() returns a ticket.
        3. Dashboard stores ticket in JS memory (_previewSessionId).
        4. Dashboard sets img.src = /media-preview/mjpeg?session_id=<id>.
        5. Browser fetches the MJPEG stream using the session ticket.

    Evre 9E additions:
        6. Dashboard calls POST /media-preview/session/refresh to extend TTL.
        7. Dashboard calls POST /media-preview/session/revoke to cancel.
        8. GET /media-preview/session/status returns remaining TTL.

    TOKEN VALUE IS NEVER STORED OR RETURNED BY THIS SERVICE.
    No disk writes.  No logging of session IDs internally.
    """

    def __init__(self, ttl_seconds: int = _DEFAULT_TTL_SECONDS) -> None:
        self._default_ttl: int = ttl_seconds
        self._sessions: dict[str, PreviewSession] = {}
        self._lock = Lock()

    # ── Internal helper ───────────────────────────────────────────────────────

    def _is_active(self, session: PreviewSession) -> bool:
        """Return True if session is not revoked and not expired."""
        return not session.revoked and time.monotonic() <= session.expires_at

    # ── Public API ────────────────────────────────────────────────────────────

    def create_session(
        self,
        client_host: str,
        ttl_seconds: int | None = None,
    ) -> PreviewSession:
        """Create a new short-lived, cryptographically random session ticket.

        SESSION ID IS NOT THE PREVIEW TOKEN.
        Generated with secrets.token_urlsafe(32) — 256 bits of randomness.
        Memory-only.  No disk write.
        """
        session_id = secrets.token_urlsafe(32)
        now = time.monotonic()
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        session = PreviewSession(
            session_id=session_id,
            client_host=client_host,
            created_at=now,
            expires_at=now + ttl,
        )
        with self._lock:
            self._sessions[session_id] = session
        return session

    def get_session(
        self,
        session_id: str,
        client_host: str | None = None,
    ) -> PreviewSession | None:
        """Return an active session by id, or None if not found/invalid.

        If client_host is provided, also verifies host binding.
        Returns None for: unknown, expired, revoked, or wrong host.
        No side effects.
        """
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            return None
        if not self._is_active(session):
            return None
        if client_host is not None and session.client_host != client_host:
            return None
        return session

    def validate_session(self, session_id: str, client_host: str) -> bool:
        """Return True iff session exists, is unexpired, unrevoked, and
        client_host matches.

        Returns False for: unknown, revoked, expired, or wrong host.
        No side effects.
        """
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            return False
        if session.revoked:
            return False
        if time.monotonic() > session.expires_at:
            return False
        if session.client_host != client_host:
            return False
        return True

    def refresh_session(
        self,
        session_id: str,
        client_host: str,
        ttl_seconds: int | None = None,
    ) -> PreviewSession | None:
        """Extend the TTL of an existing, valid session.

        SESSION ID IS PRESERVED — only expires_at is updated.
        TOKEN VALUE IS NEVER INVOLVED.
        Memory-only.  No disk write.

        Returns updated session on success, or None if:
        - session not found / expired / revoked / wrong client_host
        """
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            if not self._is_active(session):
                return None
            if session.client_host != client_host:
                return None
            updated = replace(session, expires_at=time.monotonic() + ttl)
            self._sessions[session_id] = updated
        return updated

    def revoke_session(self, session_id: str) -> bool:
        """Mark a session as revoked immediately.

        Returns False if the session does not exist.
        Revoked sessions are removed on the next cleanup_expired() call.
        """
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return False
            self._sessions[session_id] = replace(session, revoked=True)
        return True

    def revoke_all_for_client(self, client_host: str) -> int:
        """Revoke all active (non-revoked) sessions for a given client host.

        Returns the number of sessions revoked.
        Already-revoked sessions are not double-counted.
        """
        count = 0
        with self._lock:
            for sid, session in list(self._sessions.items()):
                if session.client_host == client_host and not session.revoked:
                    self._sessions[sid] = replace(session, revoked=True)
                    count += 1
        return count

    def remaining_seconds(self, session_id: str) -> int:
        """Return remaining TTL in whole seconds for a given session_id.

        Returns 0 for: not found, expired, or revoked.
        """
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None or session.revoked:
            return 0
        remaining = session.expires_at - time.monotonic()
        return max(0, int(remaining))

    def cleanup_expired(self) -> int:
        """Remove all expired and revoked sessions from memory.

        Returns the number of sessions removed.
        Thread-safe.  Safe to call periodically.
        """
        now = time.monotonic()
        with self._lock:
            to_remove = [
                sid
                for sid, s in self._sessions.items()
                if s.revoked or s.expires_at < now
            ]
            for sid in to_remove:
                del self._sessions[sid]
        return len(to_remove)

    def session_count(self) -> int:
        """Return the current number of tracked sessions (includes expired)."""
        with self._lock:
            return len(self._sessions)

    def expires_in_seconds(self, session: PreviewSession) -> int:
        """Return remaining TTL in whole seconds for a session object.

        Returns 0 if the session has already expired.
        """
        remaining = session.expires_at - time.monotonic()
        return max(0, int(remaining))

    def list_active_metadata(self) -> list[dict]:
        """Return metadata for all active (non-expired, non-revoked) sessions.

        SECURITY:
        - TOKEN IS NEVER INCLUDED.
        - session_id is masked to first 8 characters + ellipsis.
        - client_host is normalized to 'local' or 'non-local'.
        """
        now = time.monotonic()
        result = []
        with self._lock:
            for session in self._sessions.values():
                if session.revoked or session.expires_at < now:
                    continue
                remaining = max(0, int(session.expires_at - now))
                masked_id = session.session_id[:8] + "\u2026"
                result.append(
                    {
                        "session_id_masked": masked_id,
                        "client_host": (
                            "local"
                            if session.client_host in _LOCAL_HOSTS
                            else "non-local"
                        ),
                        "expires_in_seconds": remaining,
                        "revoked": False,
                    }
                )
        return result
