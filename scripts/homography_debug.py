#!/usr/bin/env python3.11
"""Homography debug helper for metadata-only point mapping."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

_ROOT_DIR = Path(__file__).resolve().parents[1]
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from app.models.schemas import CalibrationFile  # noqa: E402
from app.services.homography_service import HomographyError, HomographyService  # noqa: E402


@dataclass(frozen=True)
class HomographyDebugResult:
    calibration_id: str
    point_count: int
    x: float
    y: float
    mapped_x: float
    mapped_y: float
    method: str
    matrix: list[list[float]]
    reprojection_error_mean: float
    reprojection_error_max: float
    warnings: list[str]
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


def run_homography_debug(path: Path, x: float, y: float) -> HomographyDebugResult:
    calibration = _load_calibration(path)
    service = HomographyService()
    result = service.compute_from_points(calibration.points)
    if result.matrix is None:
        raise RuntimeError("Homography matrix not available.")

    mapped_x, mapped_y = service.apply(result.matrix, x, y)

    return HomographyDebugResult(
        calibration_id=calibration.calibration_id,
        point_count=result.point_count,
        x=float(x),
        y=float(y),
        mapped_x=mapped_x,
        mapped_y=mapped_y,
        method="homography",
        matrix=result.matrix,
        reprojection_error_mean=float(result.reprojection_error_mean or 0.0),
        reprojection_error_max=float(result.reprojection_error_max or 0.0),
        warnings=list(result.warnings),
    )


def print_result(result: HomographyDebugResult, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(result.as_metadata(), indent=2, sort_keys=True))
        return

    print("RaiseTrack AI - Homography Debug")
    print("=" * 33)
    print(f"calibration_id: {result.calibration_id}")
    print(f"point_count: {result.point_count}")
    print(f"input_point: x={result.x:g} y={result.y:g}")
    print(f"mapped_point: x={result.mapped_x:.6f} y={result.mapped_y:.6f}")
    print(f"method: {result.method}")
    print(f"matrix: {result.matrix}")
    print(f"reprojection_error_mean: {result.reprojection_error_mean:.6f}")
    print(f"reprojection_error_max: {result.reprojection_error_max:.6f}")
    print(f"warnings: {result.warnings}")
    print("HOMOGRAPHY DEBUG COMPLETE")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run metadata-only homography debug mapping.")
    parser.add_argument("--path", default="configs/calibration.homography.example.json")
    parser.add_argument("--x", required=True, type=float)
    parser.add_argument("--y", required=True, type=float)
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path).resolve()

    try:
        result = run_homography_debug(path=path, x=args.x, y=args.y)
    except (HomographyError, RuntimeError, ValueError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print_result(result, json_output=bool(args.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
