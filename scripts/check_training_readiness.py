#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7D.0: Training Readiness Check
====================================================

Dataset ve training scaffold durumunu kontrol eder.
YOLO train calistirmaz, ultralytics import etmez, model indirmez.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from plan_yolo_training import TrainingConfigError, build_training_plan, load_simple_yaml  # noqa: E402
from validate_yolo_dataset import validate_yolo_dataset  # noqa: E402


FORBIDDEN_ARTIFACT_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi"}
)
WARNING_DIRECTORIES: tuple[str, ...] = ("runs", "wandb", "mlruns")
SKIP_SCAN_DIRS: frozenset[str] = frozenset(
    {".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
)


@dataclass
class ReadinessReport:
    status: str
    ready: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    image_count: int = 0
    bbox_count: int = 0

    @property
    def exit_code(self) -> int:
        return 1 if self.errors else 0


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def scan_for_forbidden_artifacts(root: Path) -> list[Path]:
    found: list[Path] = []
    for path in root.rglob("*"):
        rel_parts = set(path.relative_to(root).parts)
        if rel_parts & SKIP_SCAN_DIRS:
            continue
        if path.is_file() and path.suffix.lower() in FORBIDDEN_ARTIFACT_EXTENSIONS:
            found.append(path)
    return found


def scan_warning_dirs(root: Path) -> list[Path]:
    found: list[Path] = []
    for name in WARNING_DIRECTORIES:
        candidate = root / name
        if candidate.exists():
            found.append(candidate)
    return found


def _load_manifest(manifest_path: Path | None, dataset_root: Path) -> dict | None:
    if manifest_path is None:
        default_manifest = dataset_root / "dataset_manifest.json"
        manifest_path = default_manifest if default_manifest.exists() else None
    if manifest_path is None or not manifest_path.exists():
        return None
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def check_readiness(
    *,
    dataset_root: Path,
    dataset_config: Path,
    training_config: Path,
    manifest_path: Path | None = None,
    root: Path | None = None,
) -> ReadinessReport:
    root = root or project_root()
    errors: list[str] = []
    warnings: list[str] = []

    if not training_config.exists():
        errors.append(f"Training config not found: {training_config}")
    if not dataset_config.exists():
        errors.append(f"Dataset config not found: {dataset_config}")

    if not errors:
        try:
            build_training_plan(load_simple_yaml(training_config))
        except TrainingConfigError as exc:
            errors.append(str(exc))

    forbidden = scan_for_forbidden_artifacts(root)
    if forbidden:
        errors.extend(f"Forbidden artifact in repo: {path}" for path in forbidden)

    warning_dirs = scan_warning_dirs(root)
    warnings.extend(f"Training output directory exists and should stay untracked: {path}" for path in warning_dirs)

    validation_report = validate_yolo_dataset(dataset_root, dataset_config if dataset_config.exists() else None)
    errors.extend(issue.message for issue in validation_report.errors)

    image_count = validation_report.image_count
    bbox_count = validation_report.bbox_count

    manifest = _load_manifest(manifest_path, dataset_root)
    if manifest is not None and not bool(manifest.get("privacy_reviewed", False)):
        warnings.append("Dataset manifest exists but privacy_reviewed is not true.")
        if image_count > 0 and bbox_count > 0:
            return ReadinessReport(
                status="NOT_READY_PRIVACY_REVIEW",
                ready=False,
                errors=errors,
                warnings=warnings,
                image_count=image_count,
                bbox_count=bbox_count,
            )

    if errors:
        return ReadinessReport(
            status="POLICY_VIOLATION",
            ready=False,
            errors=errors,
            warnings=warnings,
            image_count=image_count,
            bbox_count=bbox_count,
        )

    if image_count == 0 or bbox_count == 0:
        return ReadinessReport(
            status="NOT_READY_EMPTY_DATASET",
            ready=False,
            errors=[],
            warnings=warnings,
            image_count=image_count,
            bbox_count=bbox_count,
        )

    return ReadinessReport(
        status="READY",
        ready=True,
        errors=[],
        warnings=warnings,
        image_count=image_count,
        bbox_count=bbox_count,
    )


def print_report(report: ReadinessReport) -> None:
    print("RaiseTrack AI – Training Readiness")
    print("=" * 46)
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
        description="Check YOLO training readiness without executing training.",
    )
    parser.add_argument("--dataset", required=True, help="Dataset root")
    parser.add_argument("--dataset-config", required=True, help="Dataset config YAML")
    parser.add_argument("--training-config", required=True, help="Training config YAML")
    parser.add_argument("--manifest", default=None, help="Optional dataset manifest JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    report = check_readiness(
        dataset_root=Path(args.dataset).resolve(),
        dataset_config=Path(args.dataset_config).resolve(),
        training_config=Path(args.training_config).resolve(),
        manifest_path=Path(args.manifest).resolve() if args.manifest else None,
    )
    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
