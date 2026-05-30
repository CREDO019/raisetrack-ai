#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 7E: Intake Manifest Validator
==================================================

Pilot data intake manifest yapisini ve privacy gate on-kosullarini kontrol eder.
Goruntu icerigini analiz etmez, yuz tanima yapmaz, training calistirmaz.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


IntakeValidationStatus = Literal["PASS", "NOT_READY_PRIVACY_REVIEW", "FAIL"]
ALLOWED_USE = "hand_raise_detection_only"
FORBIDDEN_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi", ".mkv"}
)
REQUIRED_FIELDS: tuple[str, ...] = (
    "intake_version",
    "created_at",
    "source_description",
    "consent_confirmed",
    "privacy_review_required",
    "privacy_reviewed",
    "allowed_use",
    "contains_real_people",
    "face_blurring_applied",
    "files",
    "excluded_files",
    "warnings",
    "notes",
)


@dataclass
class IntakeManifestValidationReport:
    status: IntakeValidationStatus
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return 1 if self.status == "FAIL" else 0


def load_manifest(path: Path) -> tuple[dict | None, str | None]:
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


def _forbidden_entries(entries: object) -> list[str]:
    if not isinstance(entries, list):
        return []
    forbidden: list[str] = []
    for entry in entries:
        for path in _entry_paths(entry):
            if Path(path).suffix.lower() in FORBIDDEN_EXTENSIONS:
                forbidden.append(path)
    return forbidden


def validate_intake_manifest(manifest: dict) -> IntakeManifestValidationReport:
    errors: list[str] = []
    warnings: list[str] = []

    for field_name in REQUIRED_FIELDS:
        if field_name not in manifest:
            errors.append(f"Missing required field: {field_name}")

    if errors:
        return IntakeManifestValidationReport(status="FAIL", errors=errors, warnings=warnings)

    if manifest.get("allowed_use") != ALLOWED_USE:
        errors.append(f"allowed_use must be {ALLOWED_USE!r}.")

    for bool_field in (
        "consent_confirmed",
        "privacy_review_required",
        "privacy_reviewed",
        "contains_real_people",
        "face_blurring_applied",
    ):
        if not isinstance(manifest.get(bool_field), bool):
            errors.append(f"{bool_field} must be boolean.")

    if not isinstance(manifest.get("files"), list):
        errors.append("files must be a list.")
    if not isinstance(manifest.get("excluded_files"), list):
        errors.append("excluded_files must be a list.")
    if not isinstance(manifest.get("warnings"), list):
        errors.append("warnings must be a list.")
    if not isinstance(manifest.get("notes"), list):
        errors.append("notes must be a list.")

    if bool(manifest.get("contains_real_people")) and not bool(manifest.get("consent_confirmed")):
        errors.append("contains_real_people=true requires consent_confirmed=true.")

    forbidden = _forbidden_entries(manifest.get("files")) + _forbidden_entries(manifest.get("excluded_files"))
    if forbidden:
        warnings.extend([f"Forbidden artifact listed in intake manifest: {path}" for path in forbidden])

    manifest_warnings = manifest.get("warnings")
    if isinstance(manifest_warnings, list) and manifest_warnings:
        warnings.extend(str(item) for item in manifest_warnings)

    if errors:
        return IntakeManifestValidationReport(status="FAIL", errors=errors, warnings=warnings)

    if bool(manifest.get("privacy_review_required")) and not bool(manifest.get("privacy_reviewed")):
        return IntakeManifestValidationReport(
            status="NOT_READY_PRIVACY_REVIEW",
            warnings=["privacy_reviewed is not true; intake can continue but training is blocked.", *warnings],
        )

    return IntakeManifestValidationReport(status="PASS", warnings=warnings)


def print_report(report: IntakeManifestValidationReport) -> None:
    print("RaiseTrack AI - Intake Manifest Validation")
    print("=" * 48)
    for warning in report.warnings:
        print(f"[WARN] {warning}")
    for error in report.errors:
        print(f"[ERROR] {error}")

    if report.status == "PASS":
        print("INTAKE MANIFEST VALIDATION PASS")
    elif report.status == "NOT_READY_PRIVACY_REVIEW":
        print("INTAKE MANIFEST VALIDATION NOT_READY_PRIVACY_REVIEW")
    else:
        print("INTAKE MANIFEST VALIDATION FAIL")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate a RaiseTrack pilot intake manifest.")
    parser.add_argument("--manifest", required=True, help="Path to intake manifest JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    manifest, error = load_manifest(Path(args.manifest).resolve())
    if error:
        report = IntakeManifestValidationReport(status="FAIL", errors=[error])
    else:
        report = validate_intake_manifest(manifest or {})
    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
