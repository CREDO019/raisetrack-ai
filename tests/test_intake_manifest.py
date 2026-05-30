from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import create_intake_manifest as cim  # noqa: E402
import validate_intake_manifest as vim  # noqa: E402


def _make_pair(source: Path, stem: str = "venue_session_cam_frame001") -> None:
    images = source / "images"
    labels = source / "labels"
    images.mkdir(parents=True, exist_ok=True)
    labels.mkdir(parents=True, exist_ok=True)
    (images / f"{stem}.png").write_bytes(b"not-real-image-content")
    (labels / f"{stem}.txt").write_text("1 0.500000 0.250000 0.200000 0.200000\n", encoding="utf-8")


def _build_manifest(source: Path, **overrides) -> dict:
    defaults = {
        "source": source,
        "source_description": "Synthetic intake fixture",
        "consent_confirmed": False,
        "privacy_reviewed": False,
        "contains_real_people": False,
        "face_blurring_applied": False,
    }
    defaults.update(overrides)
    return cim.build_intake_manifest(**defaults)


def test_create_manifest_dry_run_json_parseable(tmp_path: Path, capsys) -> None:
    source = tmp_path / "annotated"
    _make_pair(source)
    output = tmp_path / "intake_manifest.json"

    code = cim.main(["--source", str(source), "--output", str(output), "--dry-run"])

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert code == 0
    assert output.exists() is False
    assert payload["summary"]["pair_count"] == 1
    assert payload["allowed_use"] == "hand_raise_detection_only"


def test_create_manifest_apply_writes_output(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    _make_pair(source)
    output = tmp_path / "intake_manifest.json"

    code = cim.main(["--source", str(source), "--output", str(output), "--apply"])

    assert code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["summary"]["image_count"] == 1
    assert payload["summary"]["label_count"] == 1


def test_empty_annotated_manifest_is_valid_intake_not_ready(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    (source / "images").mkdir(parents=True)
    (source / "labels").mkdir(parents=True)

    manifest = _build_manifest(source)
    report = vim.validate_intake_manifest(manifest)

    assert manifest["summary"]["pair_count"] == 0
    assert report.status == "NOT_READY_PRIVACY_REVIEW"
    assert report.exit_code == 0


def test_image_label_pair_counts_are_recorded(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    _make_pair(source, "venue_session_cam_frame001")
    (source / "images" / "missing_label.png").write_bytes(b"dummy")
    (source / "labels" / "orphan_label.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    manifest = _build_manifest(source)

    assert manifest["summary"]["image_count"] == 2
    assert manifest["summary"]["label_count"] == 2
    assert manifest["summary"]["pair_count"] == 1
    assert manifest["summary"]["missing_label_count"] == 1
    assert manifest["summary"]["orphan_label_count"] == 1


def test_name_like_filename_warning(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    _make_pair(source, "john_doe")

    manifest = _build_manifest(source)

    assert any("Name-like filename risk: john_doe" in warning for warning in manifest["warnings"])


def test_forbidden_artifact_is_excluded_and_warned(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    _make_pair(source)
    (source / "raw_clip.mp4").write_bytes(b"not-real-video")

    manifest = _build_manifest(source)

    assert manifest["excluded_files"] == [{"path": "raw_clip.mp4", "reason": "forbidden_or_large_file"}]
    assert any("raw_clip.mp4" in warning for warning in manifest["warnings"])


def test_real_people_without_consent_validation_fails(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    _make_pair(source)

    manifest = _build_manifest(
        source,
        contains_real_people=True,
        consent_confirmed=False,
        privacy_reviewed=True,
    )
    report = vim.validate_intake_manifest(manifest)

    assert report.status == "FAIL"
    assert report.exit_code == 1
    assert any("consent_confirmed=true" in error for error in report.errors)


def test_consent_and_privacy_reviewed_validation_pass(tmp_path: Path) -> None:
    source = tmp_path / "annotated"
    _make_pair(source)

    manifest = _build_manifest(
        source,
        contains_real_people=True,
        consent_confirmed=True,
        privacy_reviewed=True,
    )
    report = vim.validate_intake_manifest(manifest)

    assert report.status == "PASS"
    assert report.exit_code == 0


def test_main_reports_not_ready_privacy_review(tmp_path: Path, capsys) -> None:
    source = tmp_path / "annotated"
    _make_pair(source)
    manifest_path = tmp_path / "intake_manifest.json"
    manifest_path.write_text(json.dumps(_build_manifest(source)), encoding="utf-8")

    code = vim.main(["--manifest", str(manifest_path)])

    captured = capsys.readouterr()
    assert code == 0
    assert "INTAKE MANIFEST VALIDATION NOT_READY_PRIVACY_REVIEW" in captured.out
