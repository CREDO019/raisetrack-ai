from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from app.main import create_app


RAW_ENDPOINTS = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)
FORBIDDEN_RESPONSE_KEYS = {"frame", "image", "video", "base64"}


def _assert_metadata_only(payload: Any) -> None:
    if isinstance(payload, dict):
        assert not (set(payload) & FORBIDDEN_RESPONSE_KEYS)
        for value in payload.values():
            _assert_metadata_only(value)
    elif isinstance(payload, list):
        for value in payload:
            _assert_metadata_only(value)


def test_media_preview_status_defaults_to_disabled() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/media-preview/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "enabled": False,
        "local_only": True,
        "require_token": True,
        "operator_consent_required": True,
        "snapshot_allowed": False,
        "stream_allowed": False,
        "recording_allowed": False,
        "privacy_mode": "metadata_only_no_frame_storage",
        "message": "Media preview is disabled by default.",
    }
    _assert_metadata_only(payload)


def test_raw_media_endpoints_remain_absent() -> None:
    with TestClient(create_app()) as client:
        for endpoint in RAW_ENDPOINTS:
            assert client.get(endpoint).status_code == 404
