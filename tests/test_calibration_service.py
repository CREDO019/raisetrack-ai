from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.services.calibration_service import CalibrationLoadError, CalibrationService, HomographyNotEnabled
from app.models.schemas import CoordinateSpace


FORBIDDEN_KEYS = {"frame", "video", "base64"}


def _assert_no_forbidden_keys(value: Any) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def _calibration_payload_identity() -> dict[str, Any]:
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


def _calibration_payload_scale() -> dict[str, Any]:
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


def test_valid_calibration_load(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _calibration_payload_identity())

    service = CalibrationService.from_file(path)

    summary = service.summarize()
    assert summary["loaded"] is True
    assert summary["point_count"] == 4
    assert service.identity_mapping_supported() is True


def test_missing_file_fails() -> None:
    service = CalibrationService()
    with pytest.raises(CalibrationLoadError):
        service.load_from_file(Path("/tmp/missing-calibration.json"))


def test_duplicate_point_id_fails(tmp_path: Path) -> None:
    payload = _calibration_payload_identity()
    payload["points"][1]["id"] = "p1"
    path = tmp_path / "duplicate.json"
    _write_payload(path, payload)

    service = CalibrationService()
    with pytest.raises(CalibrationLoadError):
        service.load_from_file(path)


def test_fewer_than_four_points_fails(tmp_path: Path) -> None:
    payload = _calibration_payload_identity()
    payload["points"] = payload["points"][:3]
    path = tmp_path / "few-points.json"
    _write_payload(path, payload)

    service = CalibrationService()
    with pytest.raises(CalibrationLoadError):
        service.load_from_file(path)


def test_negative_coordinate_fails(tmp_path: Path) -> None:
    payload = _calibration_payload_identity()
    payload["points"][0]["image"] = [-1, 20]
    path = tmp_path / "negative.json"
    _write_payload(path, payload)

    service = CalibrationService()
    with pytest.raises(CalibrationLoadError):
        service.load_from_file(path)


def test_homography_disabled_maps_identity(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write_payload(path, _calibration_payload_scale())

    service = CalibrationService.from_file(path, homography_enabled=False)
    mapped = service.map_point(1343, 449, method="auto")

    assert mapped.method == "identity_placeholder"
    assert mapped.mapped_x == pytest.approx(1343)
    assert mapped.mapped_y == pytest.approx(449)
    assert mapped.homography_enabled is False
    assert mapped.homography_ready is False


def test_homography_enabled_maps_point(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write_payload(path, _calibration_payload_scale())

    service = CalibrationService.from_file(path, homography_enabled=True)
    mapped = service.map_point(1343, 449, method="auto")

    assert mapped.method == "homography"
    assert mapped.mapped_x == pytest.approx(895.3333, abs=0.1)
    assert mapped.mapped_y == pytest.approx(299.3333, abs=0.1)
    assert mapped.homography_enabled is True
    assert mapped.homography_ready is True


def test_homography_summary_fields(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write_payload(path, _calibration_payload_scale())

    service = CalibrationService.from_file(path, homography_enabled=True)
    summary = service.summarize()

    assert summary["homography_enabled"] is True
    assert summary["homography_ready"] is True
    assert summary["homography_method"] in {"cv2.findHomography", "dlt_least_squares"}
    assert summary["reprojection_error_mean"] is not None
    assert summary["reprojection_error_max"] is not None


def test_homography_warning_behavior_when_degenerate(tmp_path: Path) -> None:
    payload = _calibration_payload_scale()
    payload["points"] = [
        {"id": "p1", "label": "a", "image": [0, 0], "target": [0, 0]},
        {"id": "p2", "label": "b", "image": [100, 0], "target": [50, 0]},
        {"id": "p3", "label": "c", "image": [200, 0], "target": [100, 0]},
        {"id": "p4", "label": "d", "image": [300, 0], "target": [150, 0]},
    ]
    path = tmp_path / "degenerate.json"
    _write_payload(path, payload)

    service = CalibrationService.from_file(path, homography_enabled=True)
    summary = service.summarize()

    assert summary["homography_enabled"] is True
    assert summary["homography_ready"] is False
    assert summary["warnings"]


def test_map_point_homography_raises_when_not_ready(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write_payload(path, _calibration_payload_scale())
    service = CalibrationService.from_file(path, homography_enabled=False)

    with pytest.raises(HomographyNotEnabled):
        service.map_point_homography(10, 10)


def test_mapping_helpers_homography_ready_and_summary(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write_payload(path, _calibration_payload_scale())
    service = CalibrationService.from_file(path, homography_enabled=True)

    assert service.is_homography_ready() is True
    auto = service.map_point_auto(1343, 449)
    assert auto.method == "homography"

    summary = service.mapping_summary()
    assert summary["loaded"] is True
    assert summary["homography_enabled"] is True
    assert summary["homography_ready"] is True
    assert summary["coordinate_space"]["width"] == 1920
    assert summary["target_space"]["width"] == 1280


def test_target_space_matches_zone_space_helper(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write_payload(path, _calibration_payload_scale())
    service = CalibrationService.from_file(path, homography_enabled=True)

    matching_zone = CoordinateSpace(type="image_pixel", width=1280, height=720)
    mismatching_zone = CoordinateSpace(type="image_pixel", width=1920, height=1080)

    assert service.target_space_matches_zone_space(matching_zone) is True
    assert service.target_space_matches_zone_space(mismatching_zone) is False


def test_summary_is_metadata_only(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write_payload(path, _calibration_payload_identity())
    service = CalibrationService.from_file(path)

    summary = service.summarize()
    _assert_no_forbidden_keys(summary)
