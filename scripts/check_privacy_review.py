#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 7E: Privacy Review Gate
============================================

Intake manifest ve dataset manifest birlikte okunarak training oncesi privacy
review gate sonucu uretilir. Training calistirmaz, model indirmez, inference yapmaz.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


PrivacyReviewStatus = Literal["READY", "NOT_READY", "FAIL"]
ALLOWED_USE = "hand_raise_detection_only"
FORBIDDEN_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi", ".mkv"}
)


@dataclass
class PrivacyReviewReport:
    status: PrivacyReviewStatus
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return 1 if self.status == "FAIL" else 0


def load_json_object(path: Path) -> tuple[dict | None, str | None]:
    if not path.exists():
        return None, f"Manifest not found: {path}"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, f"Manifest JSON parse failed: {exc}"
    if not isinstance(payload, dict):
        return None, "Manifest root must be a JSON object."
    return payload, None


def _entry_paths(entry: object) -> list[str]:
    if isinstance(entry, str):
        return [entry]
    if not isinstance(entry, dict):
        return []
    paths: list[str] = []
    for key in ("path", "image", "label", "file", "name"):
        value = entry.get(key)
        if isinstance(value, str) and value:
            paths.append(value)
    return paths


def _forbidden_paths_from_manifest(manifest: dict) -> list[str]:
    forbidden: list[str] = []
    for key in ("files", "excluded_files"):
        entries = manifest.get(key, [])
        if not isinstance(entries, list):
            continue
        for entry in entries:
            for path in _entry_paths(entry):
                if Path(path).suffix.lower() in FORBIDDEN_EXTENSIONS:
                    forbidden.append(path)
    return forbidden


def check_privacy_review(intake_manifest: dict, dataset_manifest: dict) -> PrivacyReviewReport:
    errors: list[str] = []
    warnings: list[str] = []

    if intake_manifest.get("allowed_use") != ALLOWED_USE:
        errors.append(f"Intake allowed_use must be {ALLOWED_USE!r}.")

    dataset_allowed_use = dataset_manifest.get("allowed_use")
    if dataset_allowed_use is not None and dataset_allowed_use != ALLOWED_USE:
        errors.append(f"Dataset allowed_use must be {ALLOWED_USE!r} when present.")

    if bool(intake_manifest.get("contains_real_people")) and not bool(
        intake_manifest.get("consent_confirmed")
    ):
        errors.append("Real-people intake requires consent_confirmed=true.")

    forbidden = _forbidden_paths_from_manifest(intake_manifest) + _forbidden_paths_from_manifest(
        dataset_manifest
    )
    if forbidden:
        errors.extend([f"Forbidden artifact referenced by manifest: {path}" for path in forbidden])

    if errors:
        return PrivacyReviewReport(status="FAIL", errors=errors, warnings=warnings)

    if not bool(intake_manifest.get("privacy_reviewed")):
        warnings.append("Intake manifest privacy_reviewed is not true.")

    if not bool(dataset_manifest.get("privacy_reviewed")):
        warnings.append("Dataset manifest privacy_reviewed is not true.")

    if warnings:
        return PrivacyReviewReport(status="NOT_READY", warnings=warnings)

    return PrivacyReviewReport(status="READY")


def print_report(report: PrivacyReviewReport) -> None:
    print("RaiseTrack AI - Privacy Review Gate")
    print("=" * 42)
    for warning in report.warnings:
        print(f"[WARN] {warning}")
    for error in report.errors:
        print(f"[ERROR] {error}")
    print(f"PRIVACY REVIEW: {report.status}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check intake and dataset privacy review readiness.")
    parser.add_argument("--intake-manifest", required=True, help="Path to intake manifest JSON")
    parser.add_argument("--dataset-manifest", required=True, help="Path to dataset manifest JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    intake, intake_error = load_json_object(Path(args.intake_manifest).resolve())
    dataset, dataset_error = load_json_object(Path(args.dataset_manifest).resolve())
    if intake_error or dataset_error:
        report = PrivacyReviewReport(
            status="FAIL",
            errors=[message for message in (intake_error, dataset_error) if message],
        )
    else:
        report = check_privacy_review(intake or {}, dataset or {})

    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
