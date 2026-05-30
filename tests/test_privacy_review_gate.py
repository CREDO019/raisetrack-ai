from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import check_privacy_review as cpr  # noqa: E402


def _intake_manifest(**overrides) -> dict:
    manifest = {
        "intake_version": "pilot-intake-v0.1",
        "created_at": "2026-05-23T10:00:00Z",
        "source_description": "Synthetic privacy fixture",
        "consent_confirmed": True,
        "privacy_review_required": True,
        "privacy_reviewed": True,
        "allowed_use": "hand_raise_detection_only",
        "contains_real_people": False,
        "face_blurring_applied": False,
        "files": [],
        "excluded_files": [],
        "warnings": [],
        "notes": [],
    }
    manifest.update(overrides)
    return manifest


def _dataset_manifest(**overrides) -> dict:
    manifest = {
        "dataset_version": "fixture-v0.1",
        "created_at": "2026-05-23T10:00:00Z",
        "source_description": "Synthetic dataset fixture",
        "privacy_reviewed": True,
        "class_names": ["person", "raised_hand", "ambiguous"],
        "splits": {},
        "bbox_count_by_class": {},
        "excluded_files": [],
        "notes": [],
    }
    manifest.update(overrides)
    return manifest


def test_intake_privacy_false_not_ready() -> None:
    report = cpr.check_privacy_review(
        _intake_manifest(privacy_reviewed=False),
        _dataset_manifest(),
    )

    assert report.status == "NOT_READY"
    assert report.exit_code == 0


def test_dataset_privacy_false_not_ready() -> None:
    report = cpr.check_privacy_review(
        _intake_manifest(),
        _dataset_manifest(privacy_reviewed=False),
    )

    assert report.status == "NOT_READY"
    assert report.exit_code == 0


def test_both_privacy_reviewed_ready() -> None:
    report = cpr.check_privacy_review(_intake_manifest(), _dataset_manifest())

    assert report.status == "READY"
    assert report.exit_code == 0


def test_real_people_without_consent_fails() -> None:
    report = cpr.check_privacy_review(
        _intake_manifest(contains_real_people=True, consent_confirmed=False),
        _dataset_manifest(),
    )

    assert report.status == "FAIL"
    assert report.exit_code == 1


def test_forbidden_artifact_fails() -> None:
    report = cpr.check_privacy_review(
        _intake_manifest(files=[{"path": "images/sample.png"}]),
        _dataset_manifest(excluded_files=[{"path": "models/bad.pt"}]),
    )

    assert report.status == "FAIL"
    assert report.exit_code == 1
    assert any("bad.pt" in error for error in report.errors)


def test_allowed_use_mismatch_fails() -> None:
    report = cpr.check_privacy_review(
        _intake_manifest(allowed_use="face_recognition"),
        _dataset_manifest(),
    )

    assert report.status == "FAIL"
    assert report.exit_code == 1


def test_missing_manifest_controlled_error(tmp_path: Path) -> None:
    code = cpr.main(
        [
            "--intake-manifest",
            str(tmp_path / "missing_intake.json"),
            "--dataset-manifest",
            str(tmp_path / "missing_dataset.json"),
        ]
    )

    assert code == 1


def test_main_ready_output(tmp_path: Path, capsys) -> None:
    intake_path = tmp_path / "intake.json"
    dataset_path = tmp_path / "dataset.json"
    intake_path.write_text(json.dumps(_intake_manifest()), encoding="utf-8")
    dataset_path.write_text(json.dumps(_dataset_manifest()), encoding="utf-8")

    code = cpr.main(
        [
            "--intake-manifest",
            str(intake_path),
            "--dataset-manifest",
            str(dataset_path),
        ]
    )

    captured = capsys.readouterr()
    assert code == 0
    assert "PRIVACY REVIEW: READY" in captured.out
