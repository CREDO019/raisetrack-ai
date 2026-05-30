"""
tests/test_media_preview_session_routes.py
==========================================
Evre 9D – POST /media-preview/session ve MJPEG session_id erişim testleri.

Güvenlik kontrolleri:
- Token response'a asla yazılmaz.
- session_id benzersiz ve kısa ömürlüdür.
- Expired/invalid session → 403.
- Raw legacy endpointler → 404.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app

_TOKEN_HEADER = "X-RaiseTrack-Preview-Token"
_CORRECT_TOKEN = "test-session-9d-token"
_WRONG_TOKEN = "totally-wrong-token"

SESSION_ENDPOINT = "/media-preview/session"
MJPEG_ENDPOINT = "/media-preview/mjpeg"

RAW_ENDPOINTS_404 = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)

_FORBIDDEN_FIELDS = {"frame", "image", "video", "base64", "snapshot"}


def _assert_no_token_leaked(payload: object, *tokens: str) -> None:
    """payload string gösteriminde gerçek token değerleri olmamalı."""
    s = str(payload)
    for t in tokens:
        assert t not in s, f"Token sızdı: payload içinde {t!r} bulundu"


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def default_client():
    """Tüm preview flagleri kapalı (varsayılan)."""
    get_settings.cache_clear()
    with TestClient(create_app()) as c:
        yield c
    get_settings.cache_clear()


@pytest.fixture
def session_enabled_client(monkeypatch):
    """Tüm kapılar açık; doğru token ve local_only=false (TestClient uyumluluğu)."""
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM", "true")
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_LOCAL_ONLY", "false")
    get_settings.cache_clear()
    with TestClient(create_app()) as c:
        yield c
    get_settings.cache_clear()


# ─────────────────────────────────────────────────────────────────────────────
# 1. POST /media-preview/session — kapı başarısızlıkları
# ─────────────────────────────────────────────────────────────────────────────


class TestSessionEndpointGateDenials:
    def test_preview_disabled_returns_403(self, default_client):
        resp = default_client.post(SESSION_ENDPOINT)
        assert resp.status_code == 403

    def test_preview_disabled_created_false(self, default_client):
        assert default_client.post(SESSION_ENDPOINT).json()["created"] is False

    def test_preview_disabled_reason(self, default_client):
        payload = default_client.post(SESSION_ENDPOINT).json()
        assert payload["reason"] == "preview_disabled"

    def test_token_missing_returns_403(self, session_enabled_client):
        resp = session_enabled_client.post(
            SESSION_ENDPOINT, params={"operator_consent": "true"}
        )
        assert resp.status_code == 403
        # local_only kapısı non-local'ı, token kapısı token_missing'i döndürebilir
        assert resp.json()["reason"] in {
            "token_missing", "token_required", "non_local_client"
        }

    def test_wrong_token_returns_403(self, session_enabled_client):
        resp = session_enabled_client.post(
            SESSION_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        )
        assert resp.status_code == 403
        assert resp.json()["reason"] == "token_invalid"

    def test_wrong_token_not_leaked_in_response(self, session_enabled_client):
        payload = session_enabled_client.post(
            SESSION_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        ).json()
        _assert_no_token_leaked(payload, _WRONG_TOKEN, _CORRECT_TOKEN)

    def test_consent_missing_returns_403(self, session_enabled_client):
        resp = session_enabled_client.post(
            SESSION_ENDPOINT,
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        assert resp.status_code == 403
        assert resp.json()["reason"] in {
            "operator_consent_missing",
            "operator_consent_invalid",
        }

    def test_stream_not_allowed_returns_403(self, monkeypatch):
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _CORRECT_TOKEN)
        monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
        monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM", "false")
        monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_LOCAL_ONLY", "false")
        get_settings.cache_clear()
        with TestClient(create_app()) as c:
            resp = c.post(
                SESSION_ENDPOINT,
                params={"operator_consent": "true"},
                headers={_TOKEN_HEADER: _CORRECT_TOKEN},
            )
        get_settings.cache_clear()
        assert resp.status_code == 403
        assert resp.json()["reason"] == "stream_not_allowed"

    def test_denial_response_has_privacy_mode(self, default_client):
        payload = default_client.post(SESSION_ENDPOINT).json()
        assert payload.get("privacy_mode") == "metadata_only_no_frame_storage"

    def test_denial_response_has_no_forbidden_fields(self, default_client):
        payload = default_client.post(SESSION_ENDPOINT).json()
        assert not (set(payload.keys()) & _FORBIDDEN_FIELDS)


# ─────────────────────────────────────────────────────────────────────────────
# 2. POST /media-preview/session — başarılı yanıt
# ─────────────────────────────────────────────────────────────────────────────


class TestSessionEndpointSuccess:
    def _create(self, client) -> dict:
        return client.post(
            SESSION_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()

    def test_returns_200(self, session_enabled_client):
        resp = session_enabled_client.post(
            SESSION_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        assert resp.status_code == 200

    def test_created_true(self, session_enabled_client):
        assert self._create(session_enabled_client)["created"] is True

    def test_session_id_present(self, session_enabled_client):
        payload = self._create(session_enabled_client)
        assert "session_id" in payload
        assert isinstance(payload["session_id"], str)
        assert len(payload["session_id"]) > 0

    def test_expires_in_seconds_present_and_positive(self, session_enabled_client):
        payload = self._create(session_enabled_client)
        assert "expires_in_seconds" in payload
        assert payload["expires_in_seconds"] > 0

    def test_privacy_mode_set(self, session_enabled_client):
        payload = self._create(session_enabled_client)
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"

    def test_correct_token_not_in_response(self, session_enabled_client):
        payload = self._create(session_enabled_client)
        _assert_no_token_leaked(payload, _CORRECT_TOKEN)

    def test_response_has_no_forbidden_fields(self, session_enabled_client):
        payload = self._create(session_enabled_client)
        assert not (set(payload.keys()) & _FORBIDDEN_FIELDS)

    def test_session_ids_are_unique(self, session_enabled_client):
        ids = {
            self._create(session_enabled_client)["session_id"]
            for _ in range(8)
        }
        assert len(ids) == 8, "Her session_id benzersiz olmalı"


# ─────────────────────────────────────────────────────────────────────────────
# 3. GET /media-preview/mjpeg — session_id (Path B)
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegWithSession:
    def _create_session(self, client) -> str:
        payload = client.post(
            SESSION_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload.get("created") is True, f"Session oluşturulamadı: {payload}"
        return payload["session_id"]

    def test_invalid_session_returns_403(self, session_enabled_client):
        resp = session_enabled_client.get(
            MJPEG_ENDPOINT, params={"session_id": "totally-invalid-session-id"}
        )
        assert resp.status_code == 403

    def test_invalid_session_reason(self, session_enabled_client):
        payload = session_enabled_client.get(
            MJPEG_ENDPOINT, params={"session_id": "bad-session"}
        ).json()
        assert payload["reason"] == "session_invalid"

    def test_invalid_session_privacy_mode(self, session_enabled_client):
        payload = session_enabled_client.get(
            MJPEG_ENDPOINT, params={"session_id": "bad-session"}
        ).json()
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"

    def test_valid_session_camera_not_running_returns_503(self, session_enabled_client):
        sid = self._create_session(session_enabled_client)
        resp = session_enabled_client.get(MJPEG_ENDPOINT, params={"session_id": sid})
        assert resp.status_code == 503
        assert resp.json()["reason"] == "camera_not_running"

    def test_valid_session_camera_running_returns_200(self, session_enabled_client):
        sid = self._create_session(session_enabled_client)
        cam = session_enabled_client.app.state.camera_service
        with (
            patch.object(cam, "is_running", side_effect=[True, False]),
            patch.object(cam, "read_frame", return_value=None),
        ):
            resp = session_enabled_client.get(
                MJPEG_ENDPOINT, params={"session_id": sid}
            )
        assert resp.status_code == 200
        ct = resp.headers.get("content-type", "")
        assert "multipart/x-mixed-replace" in ct

    def test_expired_session_returns_403(self, session_enabled_client):
        """Süresi dolmuş session → 403 session_invalid."""
        svc = session_enabled_client.app.state.preview_session_service
        session = svc.create_session("testclient", ttl_seconds=1)
        sid = session.session_id
        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.expires_at + 5.0
            resp = session_enabled_client.get(
                MJPEG_ENDPOINT, params={"session_id": sid}
            )
        assert resp.status_code == 403
        assert resp.json()["reason"] == "session_invalid"

    def test_empty_session_id_returns_403(self, session_enabled_client):
        """Boş session_id query param → session invalid."""
        resp = session_enabled_client.get(
            MJPEG_ENDPOINT, params={"session_id": ""}
        )
        assert resp.status_code == 403

    def test_no_forbidden_fields_in_403(self, session_enabled_client):
        payload = session_enabled_client.get(
            MJPEG_ENDPOINT, params={"session_id": "invalid"}
        ).json()
        assert not (set(payload.keys()) & _FORBIDDEN_FIELDS)


# ─────────────────────────────────────────────────────────────────────────────
# 4. GET /media-preview/mjpeg — Path A (header token) hâlâ çalışıyor
# ─────────────────────────────────────────────────────────────────────────────


class TestMjpegHeaderTokenPath:
    def test_disabled_preview_returns_403(self, default_client):
        resp = default_client.get(MJPEG_ENDPOINT)
        assert resp.status_code == 403

    def test_wrong_token_returns_403(self, session_enabled_client):
        resp = session_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _WRONG_TOKEN},
        )
        assert resp.status_code == 403

    def test_valid_token_camera_not_running_returns_503(self, session_enabled_client):
        resp = session_enabled_client.get(
            MJPEG_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        )
        assert resp.status_code == 503


# ─────────────────────────────────────────────────────────────────────────────
# 5. Raw endpoint'ler varsayılan 404
# ─────────────────────────────────────────────────────────────────────────────


class TestRawEndpoints404:
    @pytest.mark.parametrize("endpoint", RAW_ENDPOINTS_404)
    def test_raw_endpoint_returns_404(self, default_client, endpoint):
        resp = default_client.get(endpoint)
        assert resp.status_code == 404, (
            f"{endpoint} → 404 bekleniyor, {resp.status_code} geldi"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 6. Evre 9E: Session Lifecycle & Audit Routes
# ─────────────────────────────────────────────────────────────────────────────


class TestSessionLifecycleRoutes:
    def _create_session(self, client) -> str:
        payload = client.post(
            SESSION_ENDPOINT,
            params={"operator_consent": "true"},
            headers={_TOKEN_HEADER: _CORRECT_TOKEN},
        ).json()
        assert payload.get("created") is True
        return payload["session_id"]

    def test_refresh_valid_session_returns_200(self, session_enabled_client):
        sid = self._create_session(session_enabled_client)
        resp = session_enabled_client.post(
            "/media-preview/session/refresh",
            json={"session_id": sid}
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["refreshed"] is True
        assert payload["session_id"] == sid
        assert payload["expires_in_seconds"] > 0
        assert "yenilendi" in payload["message"]
        _assert_no_token_leaked(payload, _CORRECT_TOKEN)

    def test_refresh_invalid_session_returns_refreshed_false(self, session_enabled_client):
        resp = session_enabled_client.post(
            "/media-preview/session/refresh",
            json={"session_id": "totally-fake-session-id"}
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["refreshed"] is False
        assert payload["reason"] == "session_invalid"

    def test_revoke_valid_session_returns_200(self, session_enabled_client):
        sid = self._create_session(session_enabled_client)
        resp = session_enabled_client.post(
            "/media-preview/session/revoke",
            json={"session_id": sid}
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["revoked"] is True
        assert "iptal edildi" in payload["message"]

        # Validate that session is no longer active in validate_session
        svc = session_enabled_client.app.state.preview_session_service
        assert svc.validate_session(sid, "testclient") is False

    def test_revoke_invalid_session_returns_revoked_false(self, session_enabled_client):
        resp = session_enabled_client.post(
            "/media-preview/session/revoke",
            json={"session_id": "fake-session-id-123"}
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["revoked"] is False

    def test_session_status_valid_returns_200(self, session_enabled_client):
        sid = self._create_session(session_enabled_client)
        resp = session_enabled_client.get(
            "/media-preview/session/status",
            params={"session_id": sid}
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["valid"] is True
        assert payload["expires_in_seconds"] > 0
        assert payload["client_bound"] is True

    def test_session_status_invalid_returns_valid_false(self, session_enabled_client):
        resp = session_enabled_client.get(
            "/media-preview/session/status",
            params={"session_id": "fake-session-id"}
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["valid"] is False
        assert payload["reason"] == "session_not_found"

    def test_audit_recent_returns_events(self, session_enabled_client):
        self._create_session(session_enabled_client)

        resp = session_enabled_client.get("/media-preview/audit/recent", params={"limit": 5})
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["count"] >= 1
        assert "events" in payload

        event = payload["events"][0]
        assert "audit_id" in event
        assert "request_type" in event
        assert "decision" in event
        assert "reason" in event
        assert event["local_client"] is True
        assert event["client_host_masked"] == "local"
        assert event["session_id_masked"].endswith("…") or event["session_id_masked"] is None
        _assert_no_token_leaked(event, _CORRECT_TOKEN)

