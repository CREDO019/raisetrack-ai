from __future__ import annotations

from dataclasses import asdict
from typing import Any

import pytest

from app.models.schemas import CalibrationFile
from app.services.homography_service import HomographyService, HomographyValidationError


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


def _assert_no_forbidden_keys(value: Any) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def _calibration_scale() -> CalibrationFile:
    return CalibrationFile.model_validate(
        {
            "calibration_id": "demo-homography-001",
            "venue_id": "live-test-room",
            "camera_id": "live-cam-001",
            "coordinate_space": {"type": "image_pixel", "width": 1920, "height": 1080},
            "target_space": {"type": "stage_plane", "width": 1280, "height": 720, "unit": "pixel"},
            "points": [
                {"id": "p1", "label": "sol ust", "image": [0, 0], "target": [0, 0]},
                {"id": "p2", "label": "sag ust", "image": [1920, 0], "target": [1280, 0]},
                {"id": "p3", "label": "sag alt", "image": [1920, 1080], "target": [1280, 720]},
                {"id": "p4", "label": "sol alt", "image": [0, 1080], "target": [0, 720]},
            ],
            "privacy_mode": "metadata_only_no_frame_storage",
            "purpose": "calibration_only_no_identity_tracking",
        }
    )


def test_compute_matrix_is_3x3() -> None:
    calibration = _calibration_scale()
    service = HomographyService()

    result = service.compute_from_points(calibration.points)

    assert result.enabled is True
    assert result.point_count == 4
    assert result.matrix is not None
    assert len(result.matrix) == 3
    assert all(len(row) == 3 for row in result.matrix)


def test_scale_example_maps_point_correctly() -> None:
    calibration = _calibration_scale()
    service = HomographyService()

    result = service.compute_from_points(calibration.points)
    assert result.matrix is not None

    mapped_x, mapped_y = service.apply(result.matrix, 1343, 449)
    assert mapped_x == pytest.approx(895.3333, abs=0.1)
    assert mapped_y == pytest.approx(299.3333, abs=0.1)


def test_point_count_less_than_four_fails() -> None:
    calibration = _calibration_scale()
    service = HomographyService()

    with pytest.raises(HomographyValidationError):
        service.compute_from_points(calibration.points[:3])


def test_invalid_matrix_fails() -> None:
    service = HomographyService()

    with pytest.raises(HomographyValidationError):
        service.validate_matrix([[1.0, 0.0], [0.0, 1.0]])


def test_reprojection_error_near_zero_for_simple_scale() -> None:
    calibration = _calibration_scale()
    service = HomographyService()

    result = service.compute_from_points(calibration.points)

    assert result.reprojection_error_mean is not None
    assert result.reprojection_error_max is not None
    assert result.reprojection_error_mean == pytest.approx(0.0, abs=1e-6)
    assert result.reprojection_error_max == pytest.approx(0.0, abs=1e-6)


def test_result_metadata_has_no_raw_media_keys() -> None:
    calibration = _calibration_scale()
    service = HomographyService()

    result = service.compute_from_points(calibration.points)
    payload = asdict(result)

    _assert_no_forbidden_keys(payload)
