"""
tests/test_media_preview_stream.py
====================================
Evre 9C – /media-preview/mjpeg endpoint testleri.

Kontrol edilen senaryolar:
  - Default preview disabled → 403, reason=preview_disabled
  - Preview enabled + allow_stream=False + all other gates pass → 403, stream_not_allowed
  - Token eksik → 403, token_missing
  - Token yanlış → 403, token_invalid; token değeri sızmıyor
  - Consent eksik → 403, operator_consent_missing
  - Non-local client → 403, non_local_client
  - Tüm kapılar açık + kamera çalışmıyor → 503, camera_not_running
  - Tüm kapılar açık + kamera çalışıyor → 200, multipart/x-mixed-replace
  - Başarılı yanıt boundary içeriyor, Content-Type image/jpeg satırı var
  - 403/503 yanıtlarda frame/image/video/base64 anahtarı yok
  - Token değeri asla yanıta sızmıyor
  - /camera/frame, /camera/snapshot, /camera/stream hâlâ 404
  - /loop/frame, /loop/snapshot, /loop/stream hâlâ 404
  - MediaPolicy.evaluate_stream_access() birim testleri
"""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

_TOKEN_HEADER = "X-RaiseTrack-Preview-Token"
_CORRECT_TOKEN = "test-stream-token-9c"
_WRONG_TOKEN = "wrong-stream-token-9c"

MJPEG_ENDPOINT = "/media-preview/mjpeg"

# Raw endpoints that must stay 404 forever
RAW_ENDPOINTS_404 = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)

# Keys that must NEVER appear in any denial JSON response
FORBIDDEN_RESPONSE_KEYS = {"frame", "image", "video", "base64", "snapshot", "stream_data"}

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _assert_metadata_only(payload: Any) -> None:
    """Recursively assert no forbidden media keys appear in any JSON response."""
    if isinstance(payload, dict):
        assert not (set(payload) & FORBIDDEN_RESPONSE_KEYS), (
            f"Response contains forbidden media key(s): {set(payload) & FORBIDDEN_RESPONSE_KEYS}"
        )
        for value in payload.values():
            _assert_metadata_only(value)
    elif isinstance(payload, list):
        for item in payload:
            _assert_metadata_only(item)


def _assert_token_not_leaked(payload: Any, *tokens: str) -> None:
    """Assert that none of the given token values appear in the response."""
    payload_str = str(payload)
    for token in tokens:
        assert token not in payload_str, (
            f"Token value leaked into response: {payload_str[:200]}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def default_client() -> TestClient:
    """Client with preview disabled (factory default)."""
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        yield client
    get_settings.cache_clear()


@pytest.fixture
def stream_enabled_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Preview enabled + stream allowed + token set + local host."""
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM", "true")
    get_settings.cache_clear()
    with TestClient(create_app(), client=("127.0.0.1", 12345)) as client:
        yield client
    get_settings.cache_clear()


@pytest.fixture
def preview_enabled_no_stream_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Preview enabled but MJPEG stream NOT permitted (allow_stream=false)."""
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM", "false")
    get_settings.cache_clear()
    with TestClient(create_app(), client=("127.0.0.1", 12345)) as client:
        yield client
    get_settings.cache_clear()


# ─────────────────────────────────────────────────────────────────────────────
# 1. Default disabled → 403
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegDefaultDisabled:
    def test_returns_403(self, default_client: TestClient) -> None:
        resp = default_client.get(MJPEG_ENDPOINT)
        assert resp.status_code == 403

    def test_reason_is_preview_disabled(self, default_client: TestClient) -> None:
        payload = default_client.get(MJPEG_ENDPOINT).json()
        assert payload["reason"] == "preview_disabled"

    def test_allowed_is_false(self, default_client: TestClient) -> None:
        payload = default_client.get(MJPEG_ENDPOINT).json()
        assert payload["allowed"] is False

    def test_response_is_metadata_only(self, default_client: TestClient) -> None:
        payload = default_client.get(MJPEG_ENDPOINT).json()
        _assert_metadata_only(payload)

    def test_privacy_mode_set(self, default_client: TestClient) -> None:
        payload = default_client.get(MJPEG_ENDPOINT).json()
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Preview enabled + allow_stream=False → 403 stream_not_allowed
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegStreamNotAllowed:
    def test_returns_403(
        self, preview_enabled_no_stream_client: TestClient
    ) -> None:
        resp = preview_enabled_no_stream_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        assert resp.status_code == 403

    def test_reason_is_stream_not_allowed(
        self, preview_enabled_no_stream_client: TestClient
    ) -> None:
        payload = preview_enabled_no_stream_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["reason"] == "stream_not_allowed"
        assert payload["allowed"] is False

    def test_stream_allowed_config_is_false(
        self, preview_enabled_no_stream_client: TestClient
    ) -> None:
        payload = preview_enabled_no_stream_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["stream_allowed_config"] is False

    def test_response_is_metadata_only(
        self, preview_enabled_no_stream_client: TestClient
    ) -> None:
        payload = preview_enabled_no_stream_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        _assert_metadata_only(payload)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Token gate
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegTokenGate:
    def test_no_token_returns_403_token_missing(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            # No token header
        )
        assert resp.status_code == 403
        assert resp.json()["reason"] == "token_missing"

    def test_wrong_token_returns_403_token_invalid(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        )
        assert resp.status_code == 403
        assert resp.json()["reason"] == "token_invalid"

    def test_wrong_token_value_not_leaked(
        self, stream_enabled_client: TestClient
    ) -> None:
        payload = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        ).json()
        _assert_token_not_leaked(payload, _WRONG_TOKEN, _CORRECT_TOKEN)

    def test_no_token_response_metadata_only(
        self, stream_enabled_client: TestClient
    ) -> None:
        payload = stream_enabled_client.get(MJPEG_ENDPOINT).json()
        _assert_metadata_only(payload)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Operator consent gate
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegConsentGate:
    def test_no_consent_returns_403(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            # No operator_consent param
        )
        assert resp.status_code == 403
        assert resp.json()["reason"] in {
            "operator_consent_missing",
            "operator_consent_invalid",
        }

    def test_false_consent_returns_403(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "false"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        assert resp.status_code == 403


# ─────────────────────────────────────────────────────────────────────────────
# 5. Non-local client denied
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegNonLocalDenied:
    def test_non_local_returns_403(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.services.media_policy import MediaPolicy

        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
        policy = MediaPolicy(
            Settings().with_values({
                "media_preview_enabled": True,
                "media_preview_require_token": False,
                "media_preview_operator_consent_required": False,
                "media_preview_allow_stream": True,
            })
        )
        result = policy.evaluate_stream_access(
            client_host="192.168.1.50",  # non-local
            token=None,
            operator_consent=None,
        )
        assert result.allowed is False
        assert result.reason == "non_local_client"


# ─────────────────────────────────────────────────────────────────────────────
# 6. Camera not running → 503
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegCameraNotRunning:
    def test_returns_503(self, stream_enabled_client: TestClient) -> None:
        # By default in tests the camera is not started, so is_running() = False
        resp = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        assert resp.status_code == 503

    def test_reason_is_camera_not_running(
        self, stream_enabled_client: TestClient
    ) -> None:
        payload = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["reason"] == "camera_not_running"

    def test_response_is_metadata_only(
        self, stream_enabled_client: TestClient
    ) -> None:
        payload = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        _assert_metadata_only(payload)

    def test_privacy_mode_set(self, stream_enabled_client: TestClient) -> None:
        payload = stream_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"


# ─────────────────────────────────────────────────────────────────────────────
# 7. All gates pass + camera mocked as running → 200 MJPEG
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegSuccessStream:
    """Tests requiring a mocked running camera."""

    def _get_with_running_camera(
        self, client: TestClient, *, read_frame_return=None
    ):
        """Helper: mock camera as running, issue request, return Response."""
        camera_svc = client.app.state.camera_service
        with patch.object(camera_svc, "is_running", side_effect=[True, False]), \
             patch.object(camera_svc, "read_frame", return_value=read_frame_return):
            return client.get(
                MJPEG_ENDPOINT,
                params={"operator_consent": "true"},
                headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            )

    def test_returns_200(self, stream_enabled_client: TestClient) -> None:
        resp = self._get_with_running_camera(stream_enabled_client)
        assert resp.status_code == 200

    def test_content_type_is_multipart(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = self._get_with_running_camera(stream_enabled_client)
        assert "multipart/x-mixed-replace" in resp.headers["content-type"]

    def test_content_type_contains_boundary(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = self._get_with_running_camera(stream_enabled_client)
        assert "raisetrack_mjpeg_boundary" in resp.headers["content-type"]

    def test_cache_control_no_store(
        self, stream_enabled_client: TestClient
    ) -> None:
        resp = self._get_with_running_camera(stream_enabled_client)
        cc = resp.headers.get("cache-control", "")
        assert "no-store" in cc

    def test_one_frame_stream_contains_boundary(
        self, stream_enabled_client: TestClient
    ) -> None:
        """Mock read_frame to return one real JPEG frame then stop."""
        import numpy as np

        fake_frame = np.zeros((64, 64, 3), dtype=np.uint8)
        frames = [fake_frame]

        camera_svc = stream_enabled_client.app.state.camera_service
        with patch.object(camera_svc, "is_running", return_value=True) as mock_running, \
             patch.object(camera_svc, "read_frame") as mock_read:

            def one_frame():
                if frames:
                    return frames.pop(0)
                mock_running.return_value = False
                return None

            mock_read.side_effect = one_frame
            resp = stream_enabled_client.get(
                MJPEG_ENDPOINT,
                params={"operator_consent": "true"},
                headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            )
        assert resp.status_code == 200
        assert b"raisetrack_mjpeg_boundary" in resp.content

    def test_one_frame_stream_contains_jpeg_content_type_line(
        self, stream_enabled_client: TestClient
    ) -> None:
        """Verify MJPEG part headers are present in the response body."""
        import numpy as np

        fake_frame = np.zeros((64, 64, 3), dtype=np.uint8)
        frames = [fake_frame]

        camera_svc = stream_enabled_client.app.state.camera_service
        with patch.object(camera_svc, "is_running", return_value=True) as mock_running, \
             patch.object(camera_svc, "read_frame") as mock_read:

            def one_frame():
                if frames:
                    return frames.pop(0)
                mock_running.return_value = False
                return None

            mock_read.side_effect = one_frame
            resp = stream_enabled_client.get(
                MJPEG_ENDPOINT,
                params={"operator_consent": "true"},
                headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            )
        assert b"Content-Type: image/jpeg" in resp.content


# ─────────────────────────────────────────────────────────────────────────────
# 8. Raw media endpoints still return 404
# ─────────────────────────────────────────────────────────────────────────────


class TestRawEndpointsStill404:
    @pytest.mark.parametrize("endpoint", RAW_ENDPOINTS_404)
    def test_raw_endpoint_still_404(
        self, default_client: TestClient, endpoint: str
    ) -> None:
        assert default_client.get(endpoint).status_code == 404


# ─────────────────────────────────────────────────────────────────────────────
# 9. Unit tests for MediaPolicy.evaluate_stream_access()
# ─────────────────────────────────────────────────────────────────────────────


class TestEvaluateStreamAccessUnit:
    """Direct unit tests for the evaluate_stream_access policy method."""

    def _policy(self, **overrides) -> "MediaPolicy":  # noqa: F821
        from app.services.media_policy import MediaPolicy

        return MediaPolicy(Settings().with_values(overrides))

    def test_disabled_propagates_preview_disabled(self) -> None:
        policy = self._policy(media_preview_enabled=False)
        result = policy.evaluate_stream_access("127.0.0.1", None, None)
        assert result.allowed is False
        assert result.reason == "preview_disabled"

    def test_non_local_propagates_non_local_client(self) -> None:
        policy = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=True,
        )
        result = policy.evaluate_stream_access("10.0.0.5", None, None)
        assert result.allowed is False
        assert result.reason == "non_local_client"

    def test_stream_not_allowed_gate(self) -> None:
        policy = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=False,  # gate closed
        )
        result = policy.evaluate_stream_access("127.0.0.1", None, None)
        assert result.allowed is False
        assert result.reason == "stream_not_allowed"
        assert result.stream_allowed_config is False

    def test_all_gates_pass_returns_stream_ok(self) -> None:
        policy = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=True,
        )
        result = policy.evaluate_stream_access("127.0.0.1", None, None)
        assert result.allowed is True
        assert result.reason == "stream_ok"
        assert result.stream_allowed_config is True
        assert result.preview_mode == "mjpeg_local_preview"

    def test_token_required_propagates(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
        policy = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=True,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=True,
        )
        result = policy.evaluate_stream_access("127.0.0.1", token=None, operator_consent=None)
        assert result.allowed is False
        assert result.reason == "token_missing"

    def test_correct_token_and_stream_allowed(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
        policy = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=True,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=True,
        )
        result = policy.evaluate_stream_access(
            "127.0.0.1", token=_CORRECT_TOKEN, operator_consent=None
        )
        assert result.allowed is True
        assert result.reason == "stream_ok"

    def test_token_value_never_in_result(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
        policy = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=True,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=True,
        )
        result = policy.evaluate_stream_access(
            "127.0.0.1", token=_CORRECT_TOKEN, operator_consent=None
        )
        result_str = str(result)
        assert _CORRECT_TOKEN not in result_str

    def test_stream_allowed_config_reflects_setting(self) -> None:
        policy_on = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=True,
        )
        policy_off = self._policy(
            media_preview_enabled=True,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
            media_preview_allow_stream=False,
        )
        assert policy_on.evaluate_stream_access("127.0.0.1", None, None).stream_allowed_config is True
        assert policy_off.evaluate_stream_access("127.0.0.1", None, None).stream_allowed_config is False


# ─────────────────────────────────────────────────────────────────────────────
# 10. /media-preview/status backward compatibility
# ─────────────────────────────────────────────────────────────────────────────


class TestStatusEndpointUnchanged:
    def test_status_still_returns_200(self, default_client: TestClient) -> None:
        assert default_client.get("/media-preview/status").status_code == 200

    def test_status_disabled_by_default(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/status").json()
        assert payload["enabled"] is False

    def test_status_stream_allowed_false_by_default(
        self, default_client: TestClient
    ) -> None:
        payload = default_client.get("/media-preview/status").json()
        assert payload["stream_allowed"] is False

    def test_status_response_metadata_only(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/status").json()
        _assert_metadata_only(payload)


# ─────────────────────────────────────────────────────────────────────────────
# 11. /media-preview/handshake backward compatibility
# ─────────────────────────────────────────────────────────────────────────────


class TestHandshakeEndpointUnchanged:
    def test_handshake_still_returns_200(self, default_client: TestClient) -> None:
        assert default_client.get("/media-preview/handshake").status_code == 200

    def test_handshake_disabled_by_default(self, default_client: TestClient) -> None:
        payload = default_client.get("/media-preview/handshake").json()
        assert payload["allowed"] is False
        assert payload["reason"] == "preview_disabled"
