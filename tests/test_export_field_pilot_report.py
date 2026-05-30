"""Unit & integration tests for export_field_pilot_report.py CLI script."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_export_field_pilot_report_markdown_success(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "export_field_pilot_report.py"
    config_path = Path(__file__).parent.parent / "configs" / "venue_test_report.example.json"
    output_md = tmp_path / "field_pilot_report.md"

    cmd = [
        sys.executable,
        str(script_path),
        "--input", str(config_path),
        "--output", str(output_md),
        "--format", "markdown",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output = res.stdout

    assert output_md.exists()
    assert "FIELD PILOT REPORT EXPORT COMPLETE" in output.strip().splitlines()[-1]

    content = output_md.read_text(encoding="utf-8")
    assert "classroom_or_small_hall" in content
    assert "P1_near" in content
    assert "**KARAR SEVİYESİ:** `PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT`" in content


def test_export_field_pilot_report_json_success(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "export_field_pilot_report.py"
    config_path = Path(__file__).parent.parent / "configs" / "venue_test_report.example.json"
    output_json = tmp_path / "field_pilot_report.json"

    cmd = [
        sys.executable,
        str(script_path),
        "--input", str(config_path),
        "--output", str(output_json),
        "--format", "json",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output_lines = res.stdout.strip().splitlines()

    assert output_json.exists()
    assert output_lines[-1] == "FIELD PILOT REPORT EXPORT COMPLETE"

    json_str = "\n".join(output_lines[:-1])
    report_data = json.loads(json_str)

    assert report_data["venue_type"] == "classroom_or_small_hall"
    assert report_data["decision"] == "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT"
    assert report_data["overall_score"] == 63  # (100 + 85 + 5) / 3 = 63


def test_export_field_pilot_report_privacy_false_fail(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "export_field_pilot_report.py"
    output_md = tmp_path / "failed_report.md"

    # Create dummy JSON config with privacy_confirmed = false
    bad_config = tmp_path / "bad_config.json"
    config_data = {
        "report_version": "field-pilot-v0.1",
        "venue_type": "classroom_or_small_hall",
        "privacy_confirmed": False,
        "no_recording_confirmed": True,
        "no_identity_tracking_confirmed": True,
        "resolution": {"width": 1280, "height": 720},
        "target_fps": 30,
        "measured_preview_fps": 25,
        "test_points": [
            {
                "label": "P1",
                "distance_m": 1,
                "person_height_px": 420,
                "hand_size_px": 80,
                "zone_hit": True,
                "queue_hit": True,
            }
        ],
    }
    bad_config.write_text(json.dumps(config_data), encoding="utf-8")

    cmd = [
        sys.executable,
        str(script_path),
        "--input", str(bad_config),
        "--output", str(output_md),
        "--format", "markdown",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert res.returncode == 1
    assert "FAIL: Privacy validations not confirmed" in res.stderr


def test_export_field_pilot_report_forbidden_fields_fail(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "export_field_pilot_report.py"
    output_md = tmp_path / "failed_report.md"

    # Create config containing base64 string
    leak_config = tmp_path / "leak_config.json"
    config_data = {
        "report_version": "field-pilot-v0.1",
        "venue_type": "classroom_or_small_hall",
        "privacy_confirmed": True,
        "no_recording_confirmed": True,
        "no_identity_tracking_confirmed": True,
        "resolution": {"width": 1280, "height": 720},
        "target_fps": 30,
        "measured_preview_fps": 25,
        "test_points": [],
        "notes": ["Contains base64_blob string causing security alert"],
    }
    leak_config.write_text(json.dumps(config_data), encoding="utf-8")

    cmd = [
        sys.executable,
        str(script_path),
        "--input", str(leak_config),
        "--output", str(output_md),
        "--format", "markdown",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert res.returncode == 1
    assert "Security error" in res.stderr
