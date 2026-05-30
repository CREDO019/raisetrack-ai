#!/usr/bin/env python3.11
"""Compute homography matrix from calibration metadata."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

_ROOT_DIR = Path(__file__).resolve().parents[1]
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from app.models.schemas import CalibrationFile  # noqa: E402
from app.services.homography_service import (  # noqa: E402
    HomographyComputationResult,
    HomographyError,
    HomographyService,
)


@dataclass(frozen=True)
class ComputeHomographyOutput:
    passed: bool
    calibration_id: str | None
    point_count: int
    method: str | None
    matrix: list[list[float]] | None
    reprojection_error_mean: float | None
    reprojection_error_max: float | None
    warnings: list[str] = field(default_factory=list)
    privacy_mode: str = "metadata_only_no_frame_storage"

    def as_metadata(self) -> dict[str, Any]:
        return asdict(self)


def _load_calibration(path: Path) -> CalibrationFile:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"Calibration file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid calibration JSON: {path}") from exc

    try:
        return CalibrationFile.model_validate(payload)
    except ValidationError as exc:
        raise RuntimeError(f"Calibration schema validation failed: {exc.errors(include_url=False)}") from exc


def compute_homography(
    path: Path,
    *,
    fail_on_error_threshold: bool,
    max_error: float,
) -> ComputeHomographyOutput:
    calibration = _load_calibration(path)
    service = HomographyService()

    try:
        result: HomographyComputationResult = service.compute_from_points(calibration.points)
    except HomographyError as exc:
        return ComputeHomographyOutput(
            passed=False,
            calibration_id=calibration.calibration_id,
            point_count=len(calibration.points),
            method=None,
            matrix=None,
            reprojection_error_mean=None,
            reprojection_error_max=None,
            warnings=[str(exc)],
        )

    warnings = list(result.warnings)
    passed = result.matrix is not None

    if (
        fail_on_error_threshold
        and result.reprojection_error_max is not None
        and result.reprojection_error_max > max_error
    ):
        passed = False
        warnings.append(
            f"reprojection_error_max_above_threshold: {result.reprojection_error_max:.6f} > {max_error:.6f}"
        )

    return ComputeHomographyOutput(
        passed=passed,
        calibration_id=calibration.calibration_id,
        point_count=result.point_count,
        method=result.method,
        matrix=result.matrix,
        reprojection_error_mean=result.reprojection_error_mean,
        reprojection_error_max=result.reprojection_error_max,
        warnings=warnings,
    )


def print_output(result: ComputeHomographyOutput, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(result.as_metadata(), indent=2, sort_keys=True))
        return

    print("RaiseTrack AI - Homography Computation")
    print("=" * 40)
    if result.calibration_id:
        print(f"calibration_id: {result.calibration_id}")
    print(f"point_count: {result.point_count}")
    print(f"method: {result.method or '-'}")
    print(f"matrix: {result.matrix}")
    print(f"reprojection_error_mean: {result.reprojection_error_mean}")
    print(f"reprojection_error_max: {result.reprojection_error_max}")
    print(f"warnings: {result.warnings}")

    if result.passed:
        print("HOMOGRAPHY COMPUTATION PASS")
    else:
        print("HOMOGRAPHY COMPUTATION FAIL", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute homography matrix from calibration points.")
    parser.add_argument("--path", default="configs/calibration.homography.example.json")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-on-error-threshold", action="store_true")
    parser.add_argument("--max-error", type=float, default=25.0)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path).resolve()

    if args.max_error <= 0:
        print("[FAIL] --max-error must be greater than zero.", file=sys.stderr)
        return 1

    try:
        result = compute_homography(
            path,
            fail_on_error_threshold=bool(args.fail_on_error_threshold),
            max_error=float(args.max_error),
        )
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print_output(result, json_output=bool(args.json))
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
