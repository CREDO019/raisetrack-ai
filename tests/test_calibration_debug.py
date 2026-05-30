from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import calibration_debug as cd  # noqa: E402


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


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


def _write(path: Path) -> None:
    path.write_text(json.dumps(_payload_scale()), encoding="utf-8")


def test_debug_output_identity_default(tmp_path: Path, capsys) -> None:
    path = tmp_path / "calibration.json"
    _write(path)

    result = cd.run_calibration_debug(path=path, x=1343, y=449)
    cd.print_result(result)

    output = capsys.readouterr().out
    assert "method: identity_placeholder" in output
    assert "homography_enabled: false" in output
    assert "CALIBRATION DEBUG COMPLETE" in output


def test_debug_output_homography_enabled(tmp_path: Path) -> None:
    path = tmp_path / "calibration.json"
    _write(path)

    result = cd.run_calibration_debug(
        path=path,
        x=1343,
        y=449,
        method="auto",
        enable_homography=True,
    )

    assert result.method == "homography"
    assert result.homography_enabled is True
    assert result.homography_ready is True
    assert result.mapped_x == pytest.approx(895.3333, abs=0.1)
    assert result.mapped_y == pytest.approx(299.3333, abs=0.1)


def test_json_output_parseable_and_metadata_only(tmp_path: Path, capsys) -> None:
    path = tmp_path / "calibration.json"
    _write(path)

    result = cd.run_calibration_debug(path=path, x=1343, y=449)
    cd.print_result(result, json_output=True)

    payload = json.loads(capsys.readouterr().out)
    assert payload["mapped_x"] == 1343
    assert payload["mapped_y"] == 449
    _assert_no_forbidden_keys(payload)


def test_cli_parse() -> None:
    args = cd.build_parser().parse_args([
        "--path",
        "configs/calibration.example.json",
        "--x",
        "1343",
        "--y",
        "449",
        "--method",
        "homography",
        "--enable-homography",
    ])

    assert args.path == "configs/calibration.example.json"
    assert args.x == 1343
    assert args.y == 449
    assert args.method == "homography"
    assert args.enable_homography is True
