"""Tests for FastAPI Field Pilot API routes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_field_pilot_status_route(client: TestClient) -> None:
    resp = client.get("/field-pilot/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "available" in data
    assert "decision_level" in data
    assert "overall_score" in data
    assert data["privacy_mode"] == "metadata_only_no_frame_storage"


def test_field_pilot_report_route(client: TestClient) -> None:
    resp = client.get("/field-pilot/report")
    assert resp.status_code == 200
    data = resp.json()
    assert "privacy_confirmed" in data
    assert "no_recording_confirmed" in data
    assert "no_identity_tracking_confirmed" in data
    # Ensure forbidden parameters are not present in payload keys
    for forbidden in ["base64", "token", "session_id", "ip_address", "image_path", "video_path"]:
        assert forbidden not in data


def test_field_pilot_summary_route(client: TestClient) -> None:
    resp = client.get("/field-pilot/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "decision_level" in data
    assert "overall_score" in data
    assert "venue_type" in data
    assert "measured_preview_fps" in data
    assert "test_point_count" in data
    for forbidden in ["base64", "token", "session_id", "ip_address", "image_path", "video_path"]:
        assert forbidden not in data
