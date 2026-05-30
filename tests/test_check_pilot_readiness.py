from __future__ import annotations

import json
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import check_pilot_readiness as cpr  # noqa: E402
import create_readiness_fixture as crf  # noqa: E402
import generate_dataset_manifest as gdm  # noqa: E402


PROJECT_ROOT = Path(__file__).parent.parent
DATASET_CONFIG = PROJECT_ROOT / "configs" / "dataset.example.yaml"
TRAINING_CONFIG = PROJECT_ROOT / "configs" / "training.example.yaml"


def _make_empty_yolo(root: Path) -> Path:
    for side in ("images", "labels"):
        for split in ("train", "val", "test"):
            (root / side / split).mkdir(parents=True, exist_ok=True)
    return root


def _write_manifest(dataset: Path, *, privacy_reviewed: bool) -> Path:
    manifest = gdm.build_manifest(
        dataset_root=dataset,
        config_path=DATASET_CONFIG,
        dataset_version="fixture-v0.1",
        source_description="Synthetic readiness fixture",
        privacy_reviewed=privacy_reviewed,
    )
    path = dataset / "dataset_manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def test_empty_dataset_not_ready() -> None:
    report = cpr.check_pilot_readiness(
        dataset_root=PROJECT_ROOT / "data" / "yolo",
        dataset_config=DATASET_CONFIG,
        training_config=TRAINING_CONFIG,
    )
    assert report.status == "NOT_READY_EMPTY_DATASET"
    assert report.exit_code == 0


def test_missing_split_not_ready(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    (dataset / "images" / "train").mkdir(parents=True)
    (dataset / "labels" / "train").mkdir(parents=True)

    report = cpr.check_pilot_readiness(
        dataset_root=dataset,
        dataset_config=DATASET_CONFIG,
        training_config=TRAINING_CONFIG,
    )
    assert report.status == "NOT_READY_MISSING_SPLIT"
    assert report.exit_code == 0


def test_missing_class_not_ready(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    crf.run_create_readiness_fixture(dataset, count=9, apply=True)
    for label_path in dataset.glob("labels/*/*.txt"):
        label_path.write_text("0 0.500000 0.500000 0.400000 0.500000\n", encoding="utf-8")

    report = cpr.check_pilot_readiness(
        dataset_root=dataset,
        dataset_config=DATASET_CONFIG,
        training_config=TRAINING_CONFIG,
    )
    assert report.status == "NOT_READY_MISSING_CLASS"
    assert report.exit_code == 0


def test_manifest_privacy_false_not_ready(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    crf.run_create_readiness_fixture(dataset, count=9, apply=True)
    manifest = _write_manifest(dataset, privacy_reviewed=False)

    report = cpr.check_pilot_readiness(
        dataset_root=dataset,
        dataset_config=DATASET_CONFIG,
        training_config=TRAINING_CONFIG,
        manifest_path=manifest,
    )
    assert report.status == "NOT_READY_PRIVACY_REVIEW"
    assert report.exit_code == 0


def test_forbidden_artifact_policy_violation(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    crf.run_create_readiness_fixture(dataset, count=9, apply=True)
    (dataset / "bad.pt").write_bytes(b"not a model")

    report = cpr.check_pilot_readiness(
        dataset_root=dataset,
        dataset_config=DATASET_CONFIG,
        training_config=TRAINING_CONFIG,
    )
    assert report.status == "POLICY_VIOLATION_FORBIDDEN_ARTIFACT"
    assert report.exit_code == 1


def test_config_mismatch_exit_one(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    crf.run_create_readiness_fixture(dataset, count=9, apply=True)
    mismatched_training = tmp_path / "training.yaml"
    mismatched_training.write_text(
        "classes:\n  - person\n  - raised_hand\n  - wrong_class\n",
        encoding="utf-8",
    )

    report = cpr.check_pilot_readiness(
        dataset_root=dataset,
        dataset_config=DATASET_CONFIG,
        training_config=mismatched_training,
    )
    assert report.status == "CONFIG_MISMATCH"
    assert report.exit_code == 1


def test_readiness_fixture_with_privacy_reviewed_manifest_ready(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    crf.run_create_readiness_fixture(dataset, count=9, apply=True)
    manifest = _write_manifest(dataset, privacy_reviewed=True)

    report = cpr.check_pilot_readiness(
        dataset_root=dataset,
        dataset_config=DATASET_CONFIG,
        training_config=TRAINING_CONFIG,
        manifest_path=manifest,
    )
    assert report.status == "READY"
    assert report.exit_code == 0
    assert report.image_count == 9
    assert report.bbox_count > 0


def test_main_ready_output(tmp_path: Path, capsys) -> None:
    dataset = tmp_path / "dataset"
    crf.run_create_readiness_fixture(dataset, count=9, apply=True)
    manifest = _write_manifest(dataset, privacy_reviewed=True)

    code = cpr.main(
        [
            "--dataset",
            str(dataset),
            "--dataset-config",
            str(DATASET_CONFIG),
            "--training-config",
            str(TRAINING_CONFIG),
            "--manifest",
            str(manifest),
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "TRAINING READINESS: READY" in captured.out

