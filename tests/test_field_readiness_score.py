"""Unit & integration tests for field_readiness_score.py CLI script."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_field_readiness_score_ready_scenario() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "field_readiness_score.py"

    cmd = [
        sys.executable,
        str(script_path),
        "--frame-width", "1280",
        "--frame-height", "720",
        "--person-height-px", "350",
        "--hand-size-px", "60",
        "--zone-hit", "true",
        "--queue-hit", "true",
        "--preview-fps", "30",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output = res.stdout

    assert "Readiness Score:  100 / 100" in output
    assert "Readiness Level:  READY_FOR_MVP_DEMO" in output
    assert "Recommended Mode: near_hand_mode" in output
    assert "tüm metrikler mükemmel durumda" in output
    assert "FIELD READINESS SCORE COMPLETE" in output.strip().splitlines()[-1]


def test_field_readiness_score_partial_ready_scenario() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "field_readiness_score.py"

    cmd = [
        sys.executable,
        str(script_path),
        "--frame-width", "1280",
        "--frame-height", "720",
        "--person-height-px", "220",
        "--hand-size-px", "35",  #Borderline: -15
        "--zone-hit", "true",
        "--queue-hit", "true",
        "--preview-fps", "15",   #Low FPS: -10
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output = res.stdout

    assert "Readiness Score:  75 / 100" in output
    assert "Readiness Level:  PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT" in output
    assert "borderline" in output.lower()


def test_field_readiness_score_not_ready_scenario() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "field_readiness_score.py"

    cmd = [
        sys.executable,
        str(script_path),
        "--frame-width", "1280",
        "--frame-height", "720",
        "--person-height-px", "80",
        "--hand-size-px", "15",   #Small: -40
        "--zone-hit", "false",    #Miss: -25
        "--queue-hit", "false",   #Miss: -30
        "--preview-fps", "5",     #Very Low FPS: -20
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output = res.stdout

    # Score clamped at 0
    assert "Readiness Score:  0 / 100" in output
    assert "Readiness Level:  NOT_READY_USE_POSE_OR_YOLO_PLAN" in output
    assert "MediaPipe Hands landmark extraction is physically impossible" in output
    assert "Zone hit test failed" in output
    assert "Queue registration failed" in output
    assert "Extremely low preview FPS" in output
    assert "FIELD READINESS SCORE COMPLETE" in output.strip().splitlines()[-1]


def test_field_readiness_score_strict_privacy() -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "field_readiness_score.py"

    cmd = [
        sys.executable,
        str(script_path),
        "--frame-width", "1280",
        "--frame-height", "720",
        "--person-height-px", "350",
        "--hand-size-px", "60",
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    output_str = res.stdout.lower()

    # The console output must never contain raw base64 or credential keys
    for forbidden in ["base64", "data:image", "password", "token_value", "session_id"]:
        assert forbidden not in output_str
