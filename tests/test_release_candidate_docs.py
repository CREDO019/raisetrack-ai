from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


def test_version_file_exists_and_value_is_rc2() -> None:
    version_path = PROJECT_ROOT / "VERSION"
    assert version_path.exists()
    assert version_path.read_text(encoding="utf-8").strip() == "v1.0.0-rc2"


def test_release_manifest_is_valid_json_and_has_expected_keys() -> None:
    manifest_path = PROJECT_ROOT / "RELEASE_MANIFEST.json"
    assert manifest_path.exists()
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert payload["project_name"] == "RaiseTrack AI / SözSıra AI"
    assert payload["version"] == "v1.0.0-rc2"
    assert payload["release_type"] == "demo_mvp_release_candidate"
    assert payload["privacy_mode"] == "metadata_only_no_frame_storage"
    assert payload["features"]["demo_report_export"] is True

    # Check new rc2 feature flags
    for flag in [
        "web_preview_overlay",
        "hand_bounding_box_overlay",
        "guided_alignment_panel",
        "dashboard_auth",
        "control_endpoint_protection",
        "operator_roles_lite",
    ]:
        assert payload["features"][flag] is True

    # Exclusions exist
    assert "face_recognition" in payload["explicitly_excluded"]
    assert "re_identification" in payload["explicitly_excluded"]
    assert "bytetrack" in payload["explicitly_excluded"]
    assert "multi_camera" in payload["explicitly_excluded"]
    assert "production_deploy" in payload["explicitly_excluded"]


def test_final_release_docs_exist() -> None:
    required = [
        "RELEASE_CANDIDATE.md",
        "PRESENTATION_SCRIPT.md",
        "PROJECT_FINAL_SUMMARY.md",
        "TECHNICAL_ARCHITECTURE_FINAL.md",
        "FINAL_TEST_COMMANDS.md",
        "LIMITATIONS_AND_NEXT_STEPS.md",
    ]
    for name in required:
        path = PROJECT_ROOT / name
        assert path.exists(), f"Missing required release doc: {name}"
        assert path.stat().st_size > 120


def test_docs_contain_privacy_statements() -> None:
    release_doc = (PROJECT_ROOT / "RELEASE_CANDIDATE.md").read_text(encoding="utf-8").lower()
    summary_doc = (PROJECT_ROOT / "PROJECT_FINAL_SUMMARY.md").read_text(encoding="utf-8").lower()

    assert "yüz tanıma" in release_doc
    assert "kişi kimliği" in release_doc
    assert "metadata-only" in release_doc
    assert "yüz tanıma" in summary_doc
    assert "kişi kimliği" in summary_doc


def test_presentation_script_has_required_sections_and_auth_statement() -> None:
    script = (PROJECT_ROOT / "PRESENTATION_SCRIPT.md").read_text(encoding="utf-8").lower()
    for heading in [
        "30 saniyelik proje özeti",
        "problem tanımı",
        "çözüm",
        "mimari",
        "gizlilik yaklaşımı",
        "canlı demo akışı",
        "teknik kazanımlar",
        "kapsam dışı bırakılanlar",
        "gelecek çalışmalar",
        "kapanış cümlesi",
    ]:
        assert heading in script

    # Check presence of security control sentence
    assert "kritik kontroller, istenirse token ve operatör rolü ile korunabilecek şekilde" in script


def test_architecture_doc_contains_dashboard_auth_service() -> None:
    arch = (PROJECT_ROOT / "TECHNICAL_ARCHITECTURE_FINAL.md").read_text(encoding="utf-8").lower()
    assert "dashboardauthservice" in arch or "dashboard_auth_service" in arch
    assert "control endpoint protection flow" in arch
    assert "operator roles lite" in arch or "operator role-lite" in arch


def test_limitations_doc_lists_excluded_features() -> None:
    text = (PROJECT_ROOT / "LIMITATIONS_AND_NEXT_STEPS.md").read_text(encoding="utf-8").lower()
    for phrase in [
        "yüz tanıma yapmaz",
        "kişi kimliği izlemez",
        "çoklu kamera",
        "bytetrack",
        "yolo",
        "production deployment",
        "kvkk",
        "guided calibration ui",
        "production auth",
        "real venue pilot",
        "performance profiling",
    ]:
        assert phrase in text
