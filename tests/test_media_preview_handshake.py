"""
tests/test_media_preview_handshake.py
======================================
Evre 9B – /media-preview/handshake endpoint testleri.

Kontrol edilen senaryolar:
  - Default preview disabled → allowed=false / reason=preview_disabled
  - Preview enabled + token eksik → token_missing
  - Preview enabled + token yanlış → token_invalid
  - Preview enabled + token doğru + consent yok → operator_consent_missing
  - Preview enabled + token doğru + consent=false → operator_consent_invalid
  - Preview enabled + token doğru + consent=true + local → allowed=true
  - Non-local client → non_local_client (local_only=true)
  - Response metadata-only: frame/image/video/base64 yok
  - /camera/frame, /camera/snapshot, /camera/stream hâlâ 404
  - /loop/frame, /loop/snapshot, /loop/stream hâlâ 404
  - Handshake response'unda token değeri sızmıyor
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

_TOKEN_HEADER = "X-RaiseTrack-Preview-Token"
_CORRECT_TOKEN = "test-secret-token-9b"
_WRONG_TOKEN = "wrong-token"

RAW_ENDPOINTS = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)

FORBIDDEN_RESPONSE_KEYS = {"frame", "image", "video", "base64", "snapshot", "stream"}

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _assert_metadata_only(payload: Any) -> None:
    """Recursively assert no forbidden media keys appear in any response."""
    if isinstance(payload, dict):
        assert not (set(payload) & FORBIDDEN_RESPONSE_KEYS), (
            f"Response contains forbidden media key(s): {set(payload) & FORBIDDEN_RESPONSE_KEYS}"
        )
        for value in payload.values():
            _assert_metadata_only(value)
    elif isinstance(payload, list):
        for item in payload:
            _assert_metadata_only(item)


def _assert_token_not_leaked(payload: Any, token: str) -> None:
    """Assert the actual token value does not appear anywhere in the response."""
    payload_str = str(payload)
    assert token not in payload_str, (
        f"Token value leaked into response: {payload_str[:200]}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def default_client() -> TestClient:
    """Client with preview disabled (default state)."""
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        yield client
    get_settings.cache_clear()


@pytest.fixture
def enabled_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Client with preview enabled, token set, and local-host identity."""
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
    get_settings.cache_clear()
    # Pass client=(...) so request.client.host is 127.0.0.1 (local-only gate)
    with TestClient(create_app(), client=("127.0.0.1", 12345)) as client:
        yield client
    get_settings.cache_clear()


# ─────────────────────────────────────────────────────────────────────────────
# 1. Default disabled → preview_disabled
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeDefaultDisabled:
    def test_default_returns_allowed_false(self, default_client: TestClient) -> None:
        resp = default_client.get("/media-preview/handshake")
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["allowed"] is False

    def test_default_reason_is_preview_disabled(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/handshake").json()
        assert payload["reason"] == "preview_disabled"

    def test_default_response_is_metadata_only(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/handshake").json()
        _assert_metadata_only(payload)

    def test_default_privacy_mode_set(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/handshake").json()
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"

    def test_default_no_preview_mode_on_denied(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/handshake").json()
        # preview_mode should be null when denied
        assert payload.get("preview_mode") is None


# ─────────────────────────────────────────────────────────────────────────────
# 2. Preview enabled + token missing → token_missing
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeTokenMissing:
    def test_no_token_returns_token_missing(
        self, enabled_client: TestClient
    ) -> None:
        resp = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
        )
        payload = resp.json()
        assert payload["allowed"] is False
        assert payload["reason"] == "token_missing"

    def test_no_token_response_metadata_only(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get("/media-preview/handshake").json()
        _assert_metadata_only(payload)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Preview enabled + wrong token → token_invalid
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeTokenInvalid:
    def test_wrong_token_returns_token_invalid(
        self, enabled_client: TestClient
    ) -> None:
        resp = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        )
        payload = resp.json()
        assert payload["allowed"] is False
        assert payload["reason"] == "token_invalid"

    def test_wrong_token_value_not_leaked(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        ).json()
        _assert_token_not_leaked(payload, _WRONG_TOKEN)
        _assert_token_not_leaked(payload, _CORRECT_TOKEN)

    def test_wrong_token_response_metadata_only(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        ).json()
        _assert_metadata_only(payload)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Correct token + consent missing → operator_consent_missing
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeConsentMissing:
    def test_missing_consent_returns_consent_missing(
        self, enabled_client: TestClient
    ) -> None:
        resp = enabled_client.get(
            "/media-preview/handshake",
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            # No operator_consent param
        )
        payload = resp.json()
        assert payload["allowed"] is False
        assert payload["reason"] == "operator_consent_missing"

    def test_false_consent_returns_consent_invalid(
        self, enabled_client: TestClient
    ) -> None:
        resp = enabled_client.get(
            "/media-preview/handshake",
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            params={"operator_consent": "false"},
        )
        payload = resp.json()
        assert payload["allowed"] is False
        assert payload["reason"] in {"operator_consent_missing", "operator_consent_invalid"}


# ─────────────────────────────────────────────────────────────────────────────
# 5. All gates pass → allowed=true (handshake_ok)
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeSuccess:
    def test_full_handshake_allowed_true(
        self, enabled_client: TestClient
    ) -> None:
        resp = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        payload = resp.json()
        assert payload["allowed"] is True
        assert payload["reason"] == "handshake_ok"

    def test_success_preview_mode_is_metadata_only_handshake(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["preview_mode"] == "metadata_only_handshake"

    def test_success_no_media_keys_in_response(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        _assert_metadata_only(payload)

    def test_success_token_value_not_leaked(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        _assert_token_not_leaked(payload, _CORRECT_TOKEN)

    def test_success_privacy_mode_set(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"

    def test_success_token_present_true(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["token_present"] is True

    def test_success_operator_consent_true(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["operator_consent"] is True


# ─────────────────────────────────────────────────────────────────────────────
# 6. Non-local client denied
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeNonLocalDenied:
    def test_non_local_returns_non_local_client(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
        monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
        from app.services.media_policy import MediaPolicy
        from app.config import Settings

        policy = MediaPolicy(Settings().with_values({
            "media_preview_enabled": True,
            "media_preview_require_token": False,   # skip token gate for this test
            "media_preview_operator_consent_required": False,  # skip consent gate
        }))
        result = policy.evaluate_handshake(
            client_host="192.168.1.50",  # non-local
            token=None,
            operator_consent=None,
        )
        assert result.allowed is False
        assert result.reason == "non_local_client"

    def test_local_client_passes_locality_gate(self) -> None:
        from app.services.media_policy import MediaPolicy
        from app.config import Settings

        policy = MediaPolicy(Settings().with_values({
            "media_preview_enabled": True,
            "media_preview_require_token": False,
            "media_preview_operator_consent_required": False,
        }))
        result = policy.evaluate_handshake(
            client_host="127.0.0.1",
            token=None,
            operator_consent=None,
        )
        assert result.allowed is True
        assert result.reason == "handshake_ok"


# ─────────────────────────────────────────────────────────────────────────────
# 7. Raw media endpoints still 404
# ─────────────────────────────────────────────────────────────────────────────


class TestRawEndpointsStill404:
    def test_camera_frame_404(self, default_client: TestClient) -> None:
        assert default_client.get("/camera/frame").status_code == 404

    def test_camera_snapshot_404(self, default_client: TestClient) -> None:
        assert default_client.get("/camera/snapshot").status_code == 404

    def test_camera_stream_404(self, default_client: TestClient) -> None:
        assert default_client.get("/camera/stream").status_code == 404

    def test_loop_frame_404(self, default_client: TestClient) -> None:
        assert default_client.get("/loop/frame").status_code == 404

    def test_loop_snapshot_404(self, default_client: TestClient) -> None:
        assert default_client.get("/loop/snapshot").status_code == 404

    def test_loop_stream_404(self, default_client: TestClient) -> None:
        assert default_client.get("/loop/stream").status_code == 404

    @pytest.mark.parametrize("endpoint", RAW_ENDPOINTS)
    def test_all_raw_endpoints_parametrized(
        self, default_client: TestClient, endpoint: str
    ) -> None:
        assert default_client.get(endpoint).status_code == 404


# ─────────────────────────────────────────────────────────────────────────────
# 8. Status endpoint backward compatibility
# ─────────────────────────────────────────────────────────────────────────────


class TestStatusEndpointUnchanged:
    def test_status_still_returns_200(self, default_client: TestClient) -> None:
        resp = default_client.get("/media-preview/status")
        assert resp.status_code == 200

    def test_status_still_disabled_by_default(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/status").json()
        assert payload["enabled"] is False

    def test_status_response_metadata_only(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/status").json()
        _assert_metadata_only(payload)


# ─────────────────────────────────────────────────────────────────────────────
# 9. Token value never appears in any response field
# ─────────────────────────────────────────────────────────────────────────────


class TestTokenNotLeaked:
    def test_correct_token_not_in_disabled_response(
        self, default_client: TestClient
    ) -> None:
        payload = default_client.get(
            "/media-preview/handshake",
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        _assert_token_not_leaked(payload, _CORRECT_TOKEN)

    def test_correct_token_not_in_success_response(
        self, enabled_client: TestClient
    ) -> None:
        payload = enabled_client.get(
            "/media-preview/handshake",
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        _assert_token_not_leaked(payload, _CORRECT_TOKEN)
