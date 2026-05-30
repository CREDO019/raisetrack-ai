from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.calibration_service import CalibrationService


FORBIDDEN_KEYS = {"frame", "video", "base64"}


def _assert_no_forbidden_keys(value: Any) -> None:
    if isinstance(value, dict):
        assert not (set(value) & FORBIDDEN_KEYS)
        for nested in value.values():
            _assert_no_forbidden_keys(nested)
    elif isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def _payload_identity() -> dict[str, Any]:
    return {
        "calibration_id": "demo-calibration-001",
        "venue_id": "live-test-room",
        "camera_id": "live-cam-001",
        "coordinate_space": {
            "type": "image_pixel",
            "width": 1920,
            "height": 1080,
        },
        "target_space": {
            "type": "stage_plane",
            "width": 1920,
            "height": 1080,
            "unit": "pixel",
        },
        "points": [
            {"id": "p1", "label": "sol ust", "image": [550, 120], "target": [550, 120]},
            {"id": "p2", "label": "sag ust", "image": [1780, 120], "target": [1780, 120]},
            {"id": "p3", "label": "sag alt", "image": [1780, 820], "target": [1780, 820]},
            {"id": "p4", "label": "sol alt", "image": [550, 820], "target": [550, 820]},
        ],
        "privacy_mode": "metadata_only_no_frame_storage",
        "purpose": "calibration_only_no_identity_tracking",
    }


def _payload_scale() -> dict[str, Any]:
    return {
        "calibration_id": "demo-homography-001",
        "venue_id": "live-test-room",
        "camera_id": "live-cam-001",
        "coordinate_space": {
            "type": "image_pixel",
            "width": 1920,
            "height": 1080,
        },
        "target_space": {
            "type": "stage_plane",
            "width": 1280,
            "height": 720,
            "unit": "pixel",
        },
        "points": [
            {"id": "p1", "label": "sol ust", "image": [0, 0], "target": [0, 0]},
            {"id": "p2", "label": "sag ust", "image": [1920, 0], "target": [1280, 0]},
            {"id": "p3", "label": "sag alt", "image": [1920, 1080], "target": [1280, 720]},
            {"id": "p4", "label": "sol alt", "image": [0, 1080], "target": [0, 720]},
        ],
        "privacy_mode": "metadata_only_no_frame_storage",
        "purpose": "calibration_only_no_identity_tracking",
    }


def _write_payload(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_calibration_status_unloaded() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/calibration/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["loaded"] is False
    assert payload["point_count"] == 0
    assert payload["homography_enabled"] is False
    assert payload["homography_ready"] is False
    _assert_no_forbidden_keys(payload)


def test_calibration_status_loaded_homography_fields(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _payload_scale())

    with TestClient(create_app()) as client:
        client.app.state.calibration_service = CalibrationService.from_file(path, homography_enabled=True)
        response = client.get("/calibration/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["loaded"] is True
    assert payload["calibration_id"] == "demo-homography-001"
    assert payload["point_count"] == 4
    assert payload["homography_enabled"] is True
    assert payload["homography_ready"] is True
    assert payload["homography_method"] in {"cv2.findHomography", "dlt_least_squares"}
    _assert_no_forbidden_keys(payload)


def test_calibration_points_list(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _payload_identity())

    with TestClient(create_app()) as client:
        client.app.state.calibration_service = CalibrationService.from_file(path)
        response = client.get("/calibration/points")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 4
    assert payload["points"][0]["id"] == "p1"
    _assert_no_forbidden_keys(payload)


def test_calibration_map_point_auto_identity_when_homography_disabled(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _payload_scale())

    with TestClient(create_app()) as client:
        client.app.state.calibration_service = CalibrationService.from_file(path, homography_enabled=False)
        response = client.post("/calibration/map-point", json={"x": 1343, "y": 449, "method": "auto"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["method"] == "identity_placeholder"
    assert payload["mapped_x"] == pytest.approx(1343)
    assert payload["mapped_y"] == pytest.approx(449)
    assert payload["homography_enabled"] is False
    assert payload["homography_ready"] is False
    _assert_no_forbidden_keys(payload)


def test_calibration_map_point_auto_homography_when_enabled(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _payload_scale())

    with TestClient(create_app()) as client:
        client.app.state.calibration_service = CalibrationService.from_file(path, homography_enabled=True)
        response = client.post("/calibration/map-point", json={"x": 1343, "y": 449, "method": "auto"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["method"] == "homography"
    assert payload["mapped_x"] == pytest.approx(895.3333, abs=0.1)
    assert payload["mapped_y"] == pytest.approx(299.3333, abs=0.1)
    assert payload["homography_enabled"] is True
    assert payload["homography_ready"] is True
    _assert_no_forbidden_keys(payload)


def test_calibration_homography_endpoint_metadata_only(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _payload_scale())

    with TestClient(create_app()) as client:
        client.app.state.calibration_service = CalibrationService.from_file(path, homography_enabled=True)
        response = client.get("/calibration/homography")

    assert response.status_code == 200
    payload = response.json()
    assert payload["enabled"] is True
    assert payload["ready"] is True
    assert payload["matrix"] is not None
    assert len(payload["matrix"]) == 3
    assert payload["point_count"] == 4
    _assert_no_forbidden_keys(payload)


def test_calibration_homography_endpoint_unloaded_controlled_response() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/calibration/homography")

    assert response.status_code == 200
    payload = response.json()
    assert payload["enabled"] is False
    assert payload["ready"] is False
    assert payload["matrix"] is None
    _assert_no_forbidden_keys(payload)
