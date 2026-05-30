"""Tests for FieldPilotReportService."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from app.services.field_pilot_report_service import FieldPilotReportService


def test_field_pilot_report_service_load_success(tmp_path: Path) -> None:
    # Create a valid report config
    report_file = tmp_path / "valid_report.json"
    report_data = {
        "report_version": "field-pilot-v0.1",
        "venue_type": "classroom_or_small_hall",
        "test_date": "2026-05-30",
        "camera_device": "iPhone Continuity Camera",
        "resolution": {"width": 1280, "height": 720},
        "target_fps": 30,
        "measured_preview_fps": 25,
        "lighting_condition": "good",
        "privacy_confirmed": True,
        "no_recording_confirmed": True,
        "no_identity_tracking_confirmed": True,
        "test_points": [
            {
                "label": "P1",
                "distance_m": 1,
                "person_height_px": 420,
                "hand_size_px": 80,
                "zone_hit": True,
                "queue_hit": True
            }
        ]
    }
    report_file.write_text(json.dumps(report_data), encoding="utf-8")

    report = FieldPilotReportService.load_report(report_file)
    assert report["venue_type"] == "classroom_or_small_hall"
    assert report["overall_score"] == 100
    assert report["decision"] == "READY_FOR_MVP_DEMO"


def test_field_pilot_report_service_privacy_false_fail(tmp_path: Path) -> None:
    report_file = tmp_path / "bad_privacy.json"
    report_data = {
        "report_version": "field-pilot-v0.1",
        "venue_type": "classroom_or_small_hall",
        "privacy_confirmed": False,
        "no_recording_confirmed": True,
        "no_identity_tracking_confirmed": True,
        "test_points": []
    }
    report_file.write_text(json.dumps(report_data), encoding="utf-8")

    with pytest.raises(ValueError, match="Privacy validations not confirmed"):
        FieldPilotReportService.load_report(report_file)


def test_field_pilot_report_service_forbidden_fields_fail(tmp_path: Path) -> None:
    report_file = tmp_path / "forbidden.json"
    report_data = {
        "report_version": "field-pilot-v0.1",
        "venue_type": "classroom_or_small_hall",
        "privacy_confirmed": True,
        "no_recording_confirmed": True,
        "no_identity_tracking_confirmed": True,
        "test_points": [],
        "notes": ["Contains base64 string cause security fail"]
    }
    report_file.write_text(json.dumps(report_data), encoding="utf-8")

    with pytest.raises(ValueError, match="Security error"):
        FieldPilotReportService.load_report(report_file)


def test_field_pilot_report_service_summary(tmp_path: Path) -> None:
    report_file = tmp_path / "summary_report.json"
    report_data = {
        "report_version": "field-pilot-v0.1",
        "venue_type": "classroom_or_small_hall",
        "privacy_confirmed": True,
        "no_recording_confirmed": True,
        "no_identity_tracking_confirmed": True,
        "test_points": [
            {
                "label": "P1",
                "distance_m": 1,
                "person_height_px": 420,
                "hand_size_px": 80,
                "zone_hit": True,
                "queue_hit": True
            },
            {
                "label": "P2",
                "distance_m": 3,
                "person_height_px": 220,
                "hand_size_px": 35,
                "zone_hit": True,
                "queue_hit": True
            },
            {
                "label": "P3",
                "distance_m": 8,
                "person_height_px": 90,
                "hand_size_px": 18,
                "zone_hit": False,
                "queue_hit": False
            }
        ]
    }
    report_file.write_text(json.dumps(report_data), encoding="utf-8")

    report = FieldPilotReportService.load_report(report_file)
    summary = FieldPilotReportService.summarize_report(report)
    assert summary["test_point_count"] == 3
    assert summary["ready_points"] == 2
    assert summary["partial_points"] == 0
    assert summary["not_ready_points"] == 1

    dash_summary = FieldPilotReportService.build_dashboard_summary(report)
    assert dash_summary["overall_score"] == 63
    assert dash_summary["decision_level"] == "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT"
    assert dash_summary["venue_type"] == "classroom_or_small_hall"
