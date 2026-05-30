"""Integration tests for estimate_detection_scale.py CLI script."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_estimate_detection_scale_cli_human_output() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "estimate_detection_scale.py"
    
    # Run the CLI tool with human-readable output
    cmd = [
        sys.executable,
        str(script_path),
        "--frame-width", "1280",
        "--frame-height", "720",
        "--hand-size-px", "20",
        "--venue-type", "hall"
    ]
    
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    
    output = res.stdout
    assert "RECOMMENDED MODE:" in output
    assert "far_raised_hand_mode" in output
    assert "ESTIMATE DETECTION SCALE COMPLETE" in output.strip().splitlines()[-1]


def test_estimate_detection_scale_cli_json_output() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "estimate_detection_scale.py"
    
    # Run CLI tool with --json flag
    cmd = [
        sys.executable,
        str(script_path),
        "--frame-width", "1920",
        "--frame-height", "1080",
        "--person-height-px", "400",
        "--json"
    ]
    
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    
    output_lines = res.stdout.strip().splitlines()
    
    # JSON content is printed first, then the completion marker
    assert output_lines[-1] == "ESTIMATE DETECTION SCALE COMPLETE"
    
    json_str = "\n".join(output_lines[:-1])
    data = json.loads(json_str)
    
    assert data["recommended_mode"] == "near_hand_mode"
    assert "suggests they are close enough" in data["reason"]
    assert "confidence" in data
    assert "warnings" in data
