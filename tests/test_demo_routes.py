from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


FORBIDDEN_KEYS = {"frame", "image", "video", "base64", "token", "session_id", "client_host"}


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key.lower() not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def test_demo_status_returns_200_and_metadata_only() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/demo/status")
        assert response.status_code == 200
        payload = response.json()
        assert isinstance(payload["ready"], bool)
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"
        _assert_no_forbidden_keys(payload)


def test_demo_report_returns_200_and_required_fields() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/demo/report")
        assert response.status_code == 200
        payload = response.json()
        assert "generated_at" in payload
        assert "queue_summary" in payload
        assert "privacy_summary" in payload
        _assert_no_forbidden_keys(payload)


def test_demo_report_markdown_returns_text_markdown() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/demo/report/markdown")
        assert response.status_code == 200
        assert "text/markdown" in response.headers.get("content-type", "")
        assert response.headers.get("x-privacy-mode") == "metadata_only_no_frame_storage"
        text = response.text
        assert "Privacy Summary" in text
        assert "data:image" not in text.lower()
        assert "data:video" not in text.lower()
