from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


FORBIDDEN_KEYS = {"frame", "image", "video", "base64", "token", "session_id", "client_host"}
FORBIDDEN_SNIPPETS = ("data:image", "data:video", "base64,")


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key.lower() not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def test_demo_report_contains_required_sections() -> None:
    with TestClient(create_app()) as client:
        service = client.app.state.demo_report_service
        report = service.build_full_report()

        for key in (
            "generated_at",
            "project_version",
            "privacy_mode",
            "total_zones",
            "active_queue_count",
            "event_counts_by_state",
            "raise_counts_by_zone",
            "calibration_loaded",
            "homography_enabled",
            "homography_ready",
            "preview_enabled",
            "preview_audit_count",
            "raw_endpoint_policy",
            "limitations",
            "next_steps",
            "operator_summary",
            "privacy_summary",
            "calibration_summary",
            "queue_summary",
        ):
            assert key in report


def test_demo_report_excludes_forbidden_fields() -> None:
    with TestClient(create_app()) as client:
        service = client.app.state.demo_report_service
        report = service.build_full_report()
        _assert_no_forbidden_keys(report)


def test_markdown_export_contains_privacy_summary_and_no_raw_media_blob() -> None:
    with TestClient(create_app()) as client:
        service = client.app.state.demo_report_service
        markdown = service.export_markdown()

        assert "Privacy Summary" in markdown
        for snippet in FORBIDDEN_SNIPPETS:
            assert snippet not in markdown.lower()
