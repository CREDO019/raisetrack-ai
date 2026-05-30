#!/usr/bin/env python3.11
"""Validate calibration JSON metadata for Evre 10B/10C."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

_ROOT_DIR = Path(__file__).resolve().parents[1]
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from app.models.schemas import CalibrationFile  # noqa: E402
from app.services.calibration_service import CalibrationService, CalibrationValidationError  # noqa: E402
from app.services.homography_service import HomographyError, HomographyService  # noqa: E402


@dataclass
class CalibrationValidationResult:
    passed: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    calibration_id: str | None = None
    point_count: int = 0
    homography_ready: bool = False
    homography_method: str | None = None


def load_calibration_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as calibration_file:
            data = json.load(calibration_file)
    except (json.JSONDecodeError, OSError):
        return None
    return data if isinstance(data, dict) else None


def purpose_disallows_identity_tracking(purpose: str) -> bool:
    normalized = purpose.strip().lower()
    if not normalized:
        return False

    if "face_recognition" in normalized or "person_reid" in normalized:
        return False

    has_identity = "identity_tracking" in normalized or "identity tracking" in normalized
    has_no_identity = "no_identity_tracking" in normalized or "no identity tracking" in normalized

    if has_identity and not has_no_identity:
        return False
    return True


def _validate_schema_and_rules(payload: dict[str, Any]) -> tuple[CalibrationFile | None, list[str]]:
    errors: list[str] = []
    try:
        calibration = CalibrationFile.model_validate(payload)
    except ValidationError as exc:
        return None, [f"Schema validation failed: {exc.errors(include_url=False)}"]

    service = CalibrationService()
    try:
        service.validate_calibration(calibration)
    except CalibrationValidationError as exc:
        return calibration, [str(exc)]

    if calibration.coordinate_space.width <= 0 or calibration.coordinate_space.height <= 0:
        errors.append("coordinate_space width/height must be greater than zero.")
    if calibration.target_space.width <= 0 or calibration.target_space.height <= 0:
        errors.append("target_space width/height must be greater than zero.")
    if len(calibration.points) < 4:
        errors.append("At least four points are required.")
    if calibration.privacy_mode != "metadata_only_no_frame_storage":
        errors.append("privacy_mode must be metadata_only_no_frame_storage.")
    if not purpose_disallows_identity_tracking(calibration.purpose):
        errors.append("purpose must not enable identity tracking.")

    return calibration, errors


def validate_calibration_payload(
    payload: dict[str, Any],
    *,
    require_homography_ready: bool = False,
    max_error: float = 25.0,
) -> CalibrationValidationResult:
    calibration, errors = _validate_schema_and_rules(payload)
    if calibration is None:
        return CalibrationValidationResult(passed=False, errors=errors)

    warnings: list[str] = []
    homography_ready = False
    homography_method: str | None = None

    if require_homography_ready:
        try:
            result = HomographyService().compute_from_points(calibration.points)
            homography_method = result.method
            warnings.extend(result.warnings)
            reproj_max = float(result.reprojection_error_max or 0.0)
            homography_ready = result.matrix is not None and reproj_max <= max_error
            if not homography_ready:
                warnings.append(
                    f"reprojection_error_max_above_threshold: {reproj_max:.6f} > {max_error:.6f}"
                )
                errors.append("Homography ready state is required but not satisfied.")
        except HomographyError as exc:
            warnings.append(str(exc))
            errors.append("Homography ready state is required but computation failed.")
    else:
        try:
            result = HomographyService().compute_from_points(calibration.points)
            homography_method = result.method
            warnings.extend(result.warnings)
            if result.reprojection_error_max is not None and result.reprojection_error_max > max_error:
                warnings.append(
                    f"reprojection_error_max_above_threshold: {result.reprojection_error_max:.6f} > {max_error:.6f}"
                )
        except HomographyError as exc:
            warnings.append(f"homography_optional_warning: {exc}")

    return CalibrationValidationResult(
        passed=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        calibration_id=calibration.calibration_id,
        point_count=len(calibration.points),
        homography_ready=homography_ready,
        homography_method=homography_method,
    )


def run_validation(
    path: Path,
    *,
    require_homography_ready: bool = False,
    max_error: float = 25.0,
) -> CalibrationValidationResult:
    if not path.exists():
        return CalibrationValidationResult(passed=False, errors=[f"Calibration file not found: {path}"])

    payload = load_calibration_json(path)
    if payload is None:
        return CalibrationValidationResult(passed=False, errors=[f"Invalid calibration JSON: {path}"])

    return validate_calibration_payload(
        payload,
        require_homography_ready=require_homography_ready,
        max_error=max_error,
    )


def print_result(result: CalibrationValidationResult, path: Path) -> None:
    print("RaiseTrack AI – Calibration Validation")
    print("=" * 42)
    print(f"path: {path}")
    if result.calibration_id:
        print(f"calibration_id: {result.calibration_id}")
    print(f"point_count: {result.point_count}")
    print(f"homography_ready: {str(result.homography_ready).lower()}")
    print(f"homography_method: {result.homography_method}")

    for warning in result.warnings:
        print(f"[WARN] {warning}")

    if result.errors:
        for error in result.errors:
            print(f"[FAIL] {error}", file=sys.stderr)

    if result.passed:
        print("CALIBRATION VALIDATION PASS")
    else:
        print("CALIBRATION VALIDATION FAIL", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate RaiseTrack calibration metadata JSON.")
    parser.add_argument("--path", default="configs/calibration.example.json")
    parser.add_argument("--require-homography-ready", action="store_true")
    parser.add_argument("--max-error", type=float, default=25.0)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path).resolve()

    if args.max_error <= 0:
        print("[FAIL] --max-error must be greater than zero.", file=sys.stderr)
        return 1

    result = run_validation(
        path,
        require_homography_ready=bool(args.require_homography_ready),
        max_error=float(args.max_error),
    )
    print_result(result, path)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
