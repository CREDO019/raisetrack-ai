"""Unit & integration tests for field_validation_plan.py CLI script."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_field_validation_plan_cli_human_output() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "field_validation_plan.py"
    config_path = Path(__file__).parent.parent / "configs" / "field_validation.example.json"

    # Run CLI tool with default human-readable output
    cmd = [
        sys.executable,
        str(script_path),
        "--config", str(config_path),
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output = res.stdout

    assert "FIELD VALIDATION PLAN" in output
    assert "classroom_or_small_hall" in output
    assert "SUCCESS THRESHOLDS:" in output
    assert "FIELD VALIDATION PLAN READY" in output.strip().splitlines()[-1]


def test_field_validation_plan_cli_json_output() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "field_validation_plan.py"
    config_path = Path(__file__).parent.parent / "configs" / "field_validation.example.json"

    # Run CLI tool with --json flag
    cmd = [
        sys.executable,
        str(script_path),
        "--config", str(config_path),
        "--json",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output_lines = res.stdout.strip().splitlines()

    assert output_lines[-1] == "FIELD VALIDATION PLAN READY"

    json_str = "\n".join(output_lines[:-1])
    data = json.loads(json_str)

    assert data["venue_type"] == "classroom_or_small_hall"
    assert data["privacy_mode"] == "metadata_only_no_frame_storage"
    assert "test_distances_m" in data
    assert "success_thresholds" in data

    # Verify no raw media fields or video references exist in output keys
    for forbidden in ["frame_data", "raw_image", "video_bytes", "base64_blob"]:
        assert forbidden not in data
