"""Policy gate for local-only media preview features.

Evre 9B: Adds token validation, operator consent validation, and the
metadata-only handshake evaluation.  No frame/image/video/base64 is
produced by any method in this module.

Evre 9C: Adds StreamAccessResult and evaluate_stream_access() for the
MJPEG prototype stream gate.  No frame/image/video/base64 is produced.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from typing import Literal

from app.config import Settings


LOCAL_CLIENT_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})

# Canonical reason codes — also used as Literal type hints in schemas.
HandshakeReason = Literal[
    "preview_disabled",
    "non_local_client",
    "token_missing",
    "token_invalid",
    "operator_consent_missing",
    "operator_consent_invalid",
    "handshake_ok",
]

# Stream access reason codes (superset of HandshakeReason + stream-specific)
StreamAccessReason = Literal[
    "preview_disabled",
    "non_local_client",
    "token_missing",
    "token_invalid",
    "operator_consent_missing",
    "operator_consent_invalid",
    "stream_not_allowed",
    "stream_ok",
]


@dataclass(frozen=True)
class HandshakeResult:
    """Immutable result of evaluate_handshake(). Contains no media data."""

    allowed: bool
    reason: HandshakeReason
    message: str

    # Policy context (always metadata-only, never frame/image/base64)
    preview_enabled: bool = False
    local_only: bool = True
    token_required: bool = True
    operator_consent_required: bool = True
    local_client: bool = False
    token_present: bool = False
    operator_consent: bool = False
    preview_mode: str = "metadata_only_handshake"


@dataclass(frozen=True)
class StreamAccessResult:
    """Immutable result of evaluate_stream_access(). Contains no media data.

    TOKEN VALUE IS NEVER STORED HERE.  No frame, image, video, or base64.
    """

    allowed: bool
    reason: str
    message: str

    # Policy context (always metadata-only, never frame/image/base64)
    preview_enabled: bool = False
    local_only: bool = True
    token_required: bool = True
    operator_consent_required: bool = True
    local_client: bool = False
    token_present: bool = False
    operator_consent: bool = False
    stream_allowed_config: bool = False  # reflects media_preview_allow_stream setting
    preview_mode: str = "mjpeg_local_preview"


class MediaPolicy:
    """Keeps preview disabled unless every explicit safety gate passes.

    Token values are NEVER stored in log messages, reason strings, or
    any response field.  Only token_present (bool) is surfaced.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    # ── Basic flag accessors ─────────────────────────────────────────────────

    def is_preview_enabled(self) -> bool:
        return self._settings.media_preview_enabled

    def operator_consent_required(self) -> bool:
        return self._settings.media_preview_operator_consent_required

    def can_use_snapshot(self) -> bool:
        return self.is_preview_enabled() and self._settings.media_preview_allow_snapshot

    def can_use_stream(self) -> bool:
        return self.is_preview_enabled() and self._settings.media_preview_allow_stream

    def can_record(self) -> bool:
        return self.is_preview_enabled() and self._settings.media_preview_allow_recording

    def disabled_reason(self) -> str:
        if not self.is_preview_enabled():
            return "Media preview is disabled by default."
        if self._settings.media_preview_local_only:
            return "Media preview is restricted to local clients and requires policy authorization."
        return "Media preview requires policy authorization."

    # ── Status (used by /media-preview/status) ───────────────────────────────

    def status(self) -> dict[str, bool | str]:
        return {
            "enabled": self.is_preview_enabled(),
            "local_only": self._settings.media_preview_local_only,
            "require_token": self._settings.media_preview_require_token,
            "operator_consent_required": self.operator_consent_required(),
            "snapshot_allowed": self.can_use_snapshot(),
            "stream_allowed": self.can_use_stream(),
            "recording_allowed": self.can_record(),
            "privacy_mode": "metadata_only_no_frame_storage",
            "message": self.disabled_reason(),
        }

    # ── Gate helpers ─────────────────────────────────────────────────────────

    def is_local_client(self, client_host: str | None) -> bool:
        """True only for localhost addresses."""
        return client_host in LOCAL_CLIENT_HOSTS

    def validate_token(self, provided_token: str | None) -> bool:
        """Constant-time token comparison.  Token value is never logged.

        Returns True if:
          - require_token is False (no token needed), OR
          - the provided token matches the env-configured expected token.
        Returns False in all other cases (including missing/empty token).
        """
        if not self._settings.media_preview_require_token:
            return True
        expected = os.getenv(self._settings.media_preview_token_env)
        if not expected or not provided_token:
            return False
        # Use secrets.compare_digest to avoid timing attacks.
        return secrets.compare_digest(provided_token, expected)

    def validate_operator_consent(self, consent_value: str | bool | None) -> bool:
        """Parse and validate operator consent.

        Accepts: True, 'true', '1', 'yes' (case-insensitive).
        Rejects: None, False, empty string, anything else.
        """
        if consent_value is None:
            return False
        if isinstance(consent_value, bool):
            return consent_value
        normalized = str(consent_value).strip().lower()
        return normalized in {"true", "1", "yes", "on"}

    # ── Handshake evaluation ──────────────────────────────────────────────────

    def evaluate_handshake(
        self,
        client_host: str | None,
        token: str | None,
        operator_consent: str | bool | None,
    ) -> HandshakeResult:
        """Evaluate all preview access gates; return a metadata-only result.

        Gate order (short-circuit on first failure):
          1. preview must be enabled
          2. local-only check (if configured)
          3. token validation (if required)
          4. operator consent validation (if required)

        TOKEN VALUE IS NEVER INCLUDED IN THE RESULT.
        No frame, image, video, or base64 is produced.
        """
        local_client = self.is_local_client(client_host)
        token_present = bool(token)
        consent_valid = self.validate_operator_consent(operator_consent)

        # ── Gate 1: preview enabled ──────────────────────────────────────────
        if not self.is_preview_enabled():
            return HandshakeResult(
                allowed=False,
                reason="preview_disabled",
                message="Görüntü önizleme varsayılan olarak kapalıdır.",
                preview_enabled=False,
                local_only=self._settings.media_preview_local_only,
                token_required=self._settings.media_preview_require_token,
                operator_consent_required=self._settings.media_preview_operator_consent_required,
                local_client=local_client,
                token_present=token_present,
                operator_consent=consent_valid,
            )

        # ── Gate 2: local-only ───────────────────────────────────────────────
        if self._settings.media_preview_local_only and not local_client:
            return HandshakeResult(
                allowed=False,
                reason="non_local_client",
                message="Önizleme yalnızca yerel bağlantıdan erişilebilir.",
                preview_enabled=True,
                local_only=True,
                token_required=self._settings.media_preview_require_token,
                operator_consent_required=self._settings.media_preview_operator_consent_required,
                local_client=False,
                token_present=token_present,
                operator_consent=consent_valid,
            )

        # ── Gate 3: token ────────────────────────────────────────────────────
        if self._settings.media_preview_require_token:
            if not token_present:
                return HandshakeResult(
                    allowed=False,
                    reason="token_missing",
                    message="Preview token gerekli.",
                    preview_enabled=True,
                    local_only=self._settings.media_preview_local_only,
                    token_required=True,
                    operator_consent_required=self._settings.media_preview_operator_consent_required,
                    local_client=local_client,
                    token_present=False,
                    operator_consent=consent_valid,
                )
            if not self.validate_token(token):
                return HandshakeResult(
                    allowed=False,
                    reason="token_invalid",
                    message="Preview token geçersiz.",
                    preview_enabled=True,
                    local_only=self._settings.media_preview_local_only,
                    token_required=True,
                    operator_consent_required=self._settings.media_preview_operator_consent_required,
                    local_client=local_client,
                    token_present=True,
                    operator_consent=consent_valid,
                )

        # ── Gate 4: operator consent ─────────────────────────────────────────
        if self._settings.media_preview_operator_consent_required:
            if operator_consent is None:
                return HandshakeResult(
                    allowed=False,
                    reason="operator_consent_missing",
                    message="Operatör onayı gerekli.",
                    preview_enabled=True,
                    local_only=self._settings.media_preview_local_only,
                    token_required=self._settings.media_preview_require_token,
                    operator_consent_required=True,
                    local_client=local_client,
                    token_present=token_present,
                    operator_consent=False,
                )
            if not consent_valid:
                return HandshakeResult(
                    allowed=False,
                    reason="operator_consent_invalid",
                    message="Operatör onayı geçersiz. 'true' olarak gönderiniz.",
                    preview_enabled=True,
                    local_only=self._settings.media_preview_local_only,
                    token_required=self._settings.media_preview_require_token,
                    operator_consent_required=True,
                    local_client=local_client,
                    token_present=token_present,
                    operator_consent=False,
                )

        # ── All gates passed ─────────────────────────────────────────────────
        return HandshakeResult(
            allowed=True,
            reason="handshake_ok",
            message="Önizleme handshake başarılı. Bu evrede görüntü dönmez.",
            preview_enabled=True,
            local_only=self._settings.media_preview_local_only,
            token_required=self._settings.media_preview_require_token,
            operator_consent_required=self._settings.media_preview_operator_consent_required,
            local_client=local_client,
            token_present=token_present,
            operator_consent=True,
            preview_mode="metadata_only_handshake",
        )

    # ── Stream access evaluation ─────────────────────────────────────────────

    def evaluate_stream_access(
        self,
        client_host: str | None,
        token: str | None,
        operator_consent: str | bool | None,
    ) -> StreamAccessResult:
        """Evaluate all gates for the MJPEG stream endpoint.

        Runs the full handshake gate sequence first.  If handshake passes,
        checks the additional media_preview_allow_stream flag.

        Gate order:
          1–4. Same as evaluate_handshake (preview, local, token, consent).
          5.   media_preview_allow_stream must be True.

        TOKEN VALUE IS NEVER INCLUDED IN THE RESULT.
        No frame, image, video, or base64 is produced by this method.
        """
        handshake = self.evaluate_handshake(client_host, token, operator_consent)

        # If any of the handshake gates failed, propagate the denial.
        if not handshake.allowed:
            return StreamAccessResult(
                allowed=False,
                reason=handshake.reason,
                message=handshake.message,
                preview_enabled=handshake.preview_enabled,
                local_only=handshake.local_only,
                token_required=handshake.token_required,
                operator_consent_required=handshake.operator_consent_required,
                local_client=handshake.local_client,
                token_present=handshake.token_present,
                operator_consent=handshake.operator_consent,
                stream_allowed_config=self._settings.media_preview_allow_stream,
            )

        # ── Gate 5: stream must be explicitly enabled in config ──────────────
        if not self._settings.media_preview_allow_stream:
            return StreamAccessResult(
                allowed=False,
                reason="stream_not_allowed",
                message=(
                    "MJPEG akışı bu yapılandırmada etkinleştirilmemiş. "
                    "(media_preview_allow_stream=false)"
                ),
                preview_enabled=True,
                local_only=self._settings.media_preview_local_only,
                token_required=self._settings.media_preview_require_token,
                operator_consent_required=self._settings.media_preview_operator_consent_required,
                local_client=handshake.local_client,
                token_present=handshake.token_present,
                operator_consent=handshake.operator_consent,
                stream_allowed_config=False,
            )

        # ── All gates passed ─────────────────────────────────────────────────
        return StreamAccessResult(
            allowed=True,
            reason="stream_ok",
            message="MJPEG akışı erişimi onaylandı. Yalnızca yerel, geçici, hafızada.",
            preview_enabled=True,
            local_only=self._settings.media_preview_local_only,
            token_required=self._settings.media_preview_require_token,
            operator_consent_required=self._settings.media_preview_operator_consent_required,
            local_client=handshake.local_client,
            token_present=handshake.token_present,
            operator_consent=handshake.operator_consent,
            stream_allowed_config=True,
            preview_mode="mjpeg_local_preview",
        )

    # ── Legacy helper (kept for backward compat with older code) ─────────────

    def can_access_preview(self, client_host: str | None, token: str | None) -> bool:
        """Legacy gate — wraps evaluate_handshake with no consent check."""
        if not self.is_preview_enabled():
            return False
        if self._settings.media_preview_local_only and not self.is_local_client(client_host):
            return False
        return self.validate_token(token)
