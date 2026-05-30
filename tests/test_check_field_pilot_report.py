"""Unit & integration tests for check_field_pilot_report.py CLI script."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_check_field_pilot_report_valid_pass(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "check_field_pilot_report.py"
    report_file = tmp_path / "valid_report.md"

    # Create a valid report matching all criteria
    report_content = """# Field Pilot Report
- [x] privacy_confirmed: true
- [x] no_recording_confirmed: true
- [x] no_identity_tracking_confirmed: true
Saha Hazırlık Skoru: 85 / 100
KARAR SEVİYESİ: `READY_FOR_MVP_DEMO`
Önerilen mod: near_hand_mode
"""
    report_file.write_text(report_content, encoding="utf-8")

    cmd = [sys.executable, str(script_path), "--path", str(report_file)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)

    assert "FIELD PILOT REPORT CHECK PASS" in res.stdout.strip()


def test_check_field_pilot_report_missing_decision_fail(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "check_field_pilot_report.py"
    report_file = tmp_path / "bad_report.md"

    report_content = """# Field Pilot Report
- [x] privacy_confirmed: true
- [x] no_recording_confirmed: true
- [x] no_identity_tracking_confirmed: true
No decision is written in this report.
"""
    report_file.write_text(report_content, encoding="utf-8")

    cmd = [sys.executable, str(script_path), "--path", str(report_file)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)

    assert res.returncode == 1
    assert "FAIL: No valid Go/No-Go decision level found" in res.stderr


def test_check_field_pilot_report_forbidden_field_fail(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "check_field_pilot_report.py"
    report_file = tmp_path / "leak_report.md"

    report_content = """# Field Pilot Report
- [x] privacy_confirmed: true
- [x] no_recording_confirmed: true
- [x] no_identity_tracking_confirmed: true
KARAR SEVİYESİ: `READY_FOR_MVP_DEMO`
Sensitive token data is leaked here.
"""
    report_file.write_text(report_content, encoding="utf-8")

    cmd = [sys.executable, str(script_path), "--path", str(report_file)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)

    assert res.returncode == 1
    assert "FAIL: Forbidden field(s) or sensitive references detected" in res.stderr


def test_check_field_pilot_report_missing_privacy_fail(tmp_path: Path) -> None:
    script_path = Path(__file__).parent.parent / "scripts" / "check_field_pilot_report.py"
    report_file = tmp_path / "nopriv_report.md"

    report_content = """# Field Pilot Report
KARAR SEVİYESİ: `READY_FOR_MVP_DEMO`
"""
    report_file.write_text(report_content, encoding="utf-8")

    cmd = [sys.executable, str(script_path), "--path", str(report_file)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)

    assert res.returncode == 1
    assert "FAIL: Missing 'privacy_confirmed'" in res.stderr
