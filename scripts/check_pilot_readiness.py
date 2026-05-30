#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7D.1: Pilot Dataset Readiness Check
=========================================================

Detailed training-readiness check for pilot/dummy YOLO datasets.
Does not run training, import ultralytics, download models, or run inference.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from dataset_stats import compute_stats  # noqa: E402
from plan_yolo_training import TrainingConfigError, load_simple_yaml  # noqa: E402
from validate_yolo_dataset import SPLITS, parse_class_names_from_yaml, validate_yolo_dataset  # noqa: E402


ReadinessStatus = Literal[
    "READY",
    "NOT_READY_EMPTY_DATASET",
    "NOT_READY_MISSING_SPLIT",
    "NOT_READY_MISSING_CLASS",
    "NOT_READY_PRIVACY_REVIEW",
    "POLICY_VIOLATION_FORBIDDEN_ARTIFACT",
    "CONFIG_MISMATCH",
]
FORBIDDEN_ARTIFACT_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi"}
)
REQUIRED_CLASSES: tuple[str, ...] = ("person", "raised_hand", "ambiguous")


@dataclass
class PilotReadinessReport:
    status: ReadinessStatus
    ready: bool
    image_count: int = 0
    bbox_count: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        if self.status in {"POLICY_VIOLATION_FORBIDDEN_ARTIFACT", "CONFIG_MISMATCH"}:
            return 1
        return 0


def scan_for_forbidden_artifacts(dataset_root: Path) -> list[Path]:
    if not dataset_root.exists():
        return []
    return [
        path
        for path in dataset_root.rglob("*")
        if path.is_file() and path.suffix.lower() in FORBIDDEN_ARTIFACT_EXTENSIONS
    ]


def missing_split_dirs(dataset_root: Path) -> list[str]:
    missing: list[str] = []
    for split in SPLITS:
        for side in ("images", "labels"):
            path = dataset_root / side / split
            if not path.is_dir():
                missing.append(f"{side}/{split}")
    return missing


def _load_manifest(manifest_path: Path | None) -> tuple[dict | None, str | None]:
    if manifest_path is None:
        return None, None
    if not manifest_path.exists():
        return None, f"Manifest not found: {manifest_path}"
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8")), None
    except json.JSONDecodeError as exc:
        return None, f"Manifest JSON parse failed: {exc}"


def _dataset_config_classes(dataset_config: Path) -> list[str] | None:
    parsed = parse_class_names_from_yaml(dataset_config)
    if parsed is None:
        return None
    return [name for _, name in sorted(parsed.items())]


def _training_config_classes(training_config: Path) -> list[str] | None:
    try:
        config = load_simple_yaml(training_config)
    except TrainingConfigError:
        return None
    classes = config.get("classes")
    if not isinstance(classes, list):
        return None
    return [str(item) for item in classes]


def _class_counts_by_name(stats: dict) -> dict[str, int]:
    class_names = stats.get("class_names", {})
    class_counts = stats.get("class_counts", {})
    by_name: dict[str, int] = {}
    for class_id, class_name in class_names.items():
        by_name[class_name] = int(class_counts.get(class_id, 0))
    return by_name


def check_pilot_readiness(
    *,
    dataset_root: Path,
    dataset_config: Path,
    training_config: Path,
    manifest_path: Path | None = None,
) -> PilotReadinessReport:
    errors: list[str] = []
    warnings: list[str] = []

    forbidden = scan_for_forbidden_artifacts(dataset_root)
    if forbidden:
        return PilotReadinessReport(
            status="POLICY_VIOLATION_FORBIDDEN_ARTIFACT",
            ready=False,
            errors=[f"Forbidden artifact: {path}" for path in forbidden],
        )

    if not dataset_config.exists() or not training_config.exists():
        errors.append("Dataset config or training config is missing.")
        return PilotReadinessReport(status="CONFIG_MISMATCH", ready=False, errors=errors)

    dataset_classes = _dataset_config_classes(dataset_config)
    training_classes = _training_config_classes(training_config)
    if dataset_classes != training_classes:
        return PilotReadinessReport(
            status="CONFIG_MISMATCH",
            ready=False,
            errors=[
                f"Dataset classes {dataset_classes!r} do not match training classes {training_classes!r}."
            ],
        )

    missing_dirs = missing_split_dirs(dataset_root)
    validation_report = validate_yolo_dataset(dataset_root, dataset_config)
    stats = compute_stats(dataset_root, dataset_config) if dataset_root.exists() else {
        "totals": {"images": 0, "bboxes": 0},
        "splits": {split: {"images": 0, "labels": 0} for split in SPLITS},
        "class_counts": {},
        "class_names": {},
    }

    image_count = int(stats["totals"].get("images", validation_report.image_count))
    bbox_count = int(stats["totals"].get("bboxes", validation_report.bbox_count))

    if image_count == 0 and bbox_count == 0 and not missing_dirs:
        return PilotReadinessReport(
            status="NOT_READY_EMPTY_DATASET",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
        )

    if missing_dirs:
        return PilotReadinessReport(
            status="NOT_READY_MISSING_SPLIT",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            errors=[f"Missing split directory: {item}" for item in missing_dirs],
        )

    if validation_report.errors:
        return PilotReadinessReport(
            status="CONFIG_MISMATCH",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            errors=[issue.message for issue in validation_report.errors],
        )

    split_images = {split: int(stats["splits"][split]["images"]) for split in SPLITS}
    if any(count <= 0 for count in split_images.values()):
        return PilotReadinessReport(
            status="NOT_READY_MISSING_SPLIT",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            errors=[f"Split has no images: {split}" for split, count in split_images.items() if count <= 0],
        )

    by_name = _class_counts_by_name(stats)
    missing_classes = [class_name for class_name in REQUIRED_CLASSES if by_name.get(class_name, 0) <= 0]
    if missing_classes:
        return PilotReadinessReport(
            status="NOT_READY_MISSING_CLASS",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            errors=[f"Missing class bbox: {class_name}" for class_name in missing_classes],
        )

    manifest, manifest_error = _load_manifest(manifest_path)
    if manifest_error:
        return PilotReadinessReport(
            status="NOT_READY_PRIVACY_REVIEW",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            errors=[manifest_error],
        )

    if manifest is None:
        return PilotReadinessReport(
            status="NOT_READY_PRIVACY_REVIEW",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            warnings=["No manifest was provided."],
        )

    if not bool(manifest.get("privacy_reviewed", False)):
        return PilotReadinessReport(
            status="NOT_READY_PRIVACY_REVIEW",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            warnings=["Manifest privacy_reviewed is not true."],
        )

    manifest_classes = manifest.get("class_names")
    if manifest_classes is not None and list(manifest_classes) != list(dataset_classes):
        return PilotReadinessReport(
            status="CONFIG_MISMATCH",
            ready=False,
            image_count=image_count,
            bbox_count=bbox_count,
            errors=[f"Manifest classes {manifest_classes!r} do not match dataset classes {dataset_classes!r}."],
        )

    return PilotReadinessReport(
        status="READY",
        ready=True,
        image_count=image_count,
        bbox_count=bbox_count,
    )


def print_report(report: PilotReadinessReport) -> None:
    print("RaiseTrack AI – Pilot Readiness")
    print("=" * 42)
    print("TRAINING NOT EXECUTED")
    print(f"Images : {report.image_count}")
    print(f"BBoxes : {report.bbox_count}")

    if report.warnings:
        print()
        for warning in report.warnings:
            print(f"[WARN] {warning}")

    if report.errors:
        print()
        for error in report.errors:
            print(f"[FAIL] {error}")

    print()
    print(f"TRAINING READINESS: {report.status}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check pilot YOLO dataset readiness without training.",
    )
    parser.add_argument("--dataset", required=True, help="YOLO dataset root")
    parser.add_argument("--dataset-config", required=True, help="Dataset config YAML")
    parser.add_argument("--training-config", required=True, help="Training config YAML")
    parser.add_argument("--manifest", default=None, help="Dataset manifest JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    report = check_pilot_readiness(
        dataset_root=Path(args.dataset).resolve(),
        dataset_config=Path(args.dataset_config).resolve(),
        training_config=Path(args.training_config).resolve(),
        manifest_path=Path(args.manifest).resolve() if args.manifest else None,
    )
    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
