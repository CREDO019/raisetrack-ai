from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import compute_homography as ch  # noqa: E402


FORBIDDEN_SNIPPETS = ("data:image", "data:video", "base64,")


def _payload_scale() -> dict:
    return {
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


def _payload_with_outlier() -> dict:
    payload = _payload_scale()
    payload["points"].append(
        {"id": "p5", "label": "outlier", "image": [960, 540], "target": [900, 500]}
    )
    return payload


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_cli_pass(tmp_path: Path, capsys) -> None:
    path = tmp_path / "calibration.json"
    _write(path, _payload_scale())

    code = ch.main(["--path", str(path)])

    output = capsys.readouterr().out
    assert code == 0
    assert "HOMOGRAPHY COMPUTATION PASS" in output


def test_json_output_parseable(tmp_path: Path, capsys) -> None:
    path = tmp_path / "calibration.json"
    _write(path, _payload_scale())

    code = ch.main(["--path", str(path), "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["passed"] is True
    assert payload["matrix"] is not None


def test_error_threshold_fail(tmp_path: Path) -> None:
    path = tmp_path / "calibration_outlier.json"
    _write(path, _payload_with_outlier())

    result = ch.compute_homography(path, fail_on_error_threshold=True, max_error=1.0)
    assert result.passed is False
    assert any("reprojection_error_max_above_threshold" in w for w in result.warnings)


def test_output_has_no_raw_media_terms(tmp_path: Path, capsys) -> None:
    path = tmp_path / "calibration.json"
    _write(path, _payload_scale())

    ch.main(["--path", str(path)])
    output = capsys.readouterr().out.lower()

    for snippet in FORBIDDEN_SNIPPETS:
        assert snippet not in output
