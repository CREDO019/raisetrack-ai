from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import validate_calibration as vc  # noqa: E402


def _payload_scale() -> dict:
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


def _payload_degenerate() -> dict:
    payload = _payload_scale()
    payload["points"] = [
        {"id": "p1", "label": "a", "image": [0, 0], "target": [0, 0]},
        {"id": "p2", "label": "b", "image": [100, 0], "target": [50, 0]},
        {"id": "p3", "label": "c", "image": [200, 0], "target": [100, 0]},
        {"id": "p4", "label": "d", "image": [300, 0], "target": [150, 0]},
    ]
    return payload


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_valid_config_passes(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write(path, _payload_scale())

    result = vc.run_validation(path)
    assert result.passed is True
    assert result.point_count == 4


def test_invalid_config_fails(tmp_path: Path) -> None:
    payload = _payload_scale()
    payload["points"] = payload["points"][:3]
    path = tmp_path / "invalid.json"
    _write(path, payload)

    result = vc.run_validation(path)
    assert result.passed is False


def test_require_homography_ready_pass(tmp_path: Path) -> None:
    path = tmp_path / "scale.json"
    _write(path, _payload_scale())

    result = vc.run_validation(path, require_homography_ready=True)
    assert result.passed is True
    assert result.homography_ready is True


def test_require_homography_ready_fail(tmp_path: Path) -> None:
    path = tmp_path / "degenerate.json"
    _write(path, _payload_degenerate())

    result = vc.run_validation(path, require_homography_ready=True)
    assert result.passed is False


def test_load_calibration_json_invalid_returns_none(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text("{broken", encoding="utf-8")

    loaded = vc.load_calibration_json(path)
    assert loaded is None


def test_purpose_helper() -> None:
    assert vc.purpose_disallows_identity_tracking("calibration_only_no_identity_tracking") is True
    assert vc.purpose_disallows_identity_tracking("identity_tracking_enabled") is False


def test_main_returns_non_zero_for_missing_file() -> None:
    code = vc.main(["--path", "/tmp/does-not-exist-calibration.json"])
    assert code == 1
