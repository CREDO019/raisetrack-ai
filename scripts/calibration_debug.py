#!/usr/bin/env python3.11
"""Calibration debug helper for Evre 10B/10C mapping methods."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

_ROOT_DIR = Path(__file__).resolve().parents[1]
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from app.services.calibration_service import CalibrationLoadError, CalibrationService  # noqa: E402


@dataclass(frozen=True)
class CalibrationDebugResult:
    calibration_id: str
    point_count: int
    x: float
    y: float
    mapped_x: float
    mapped_y: float
    method: str
    homography_enabled: bool
    homography_ready: bool
    homography_method: str | None
    warnings: list[str] = field(default_factory=list)
    privacy_mode: str = "metadata_only_no_frame_storage"

    def as_metadata(self) -> dict[str, object]:
        return asdict(self)


def _parse_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    return default


def run_calibration_debug(
    path: Path,
    x: float,
    y: float,
    *,
    method: Literal["auto", "identity_placeholder", "homography"] = "auto",
    enable_homography: bool = False,
    max_error: float = 25.0,
) -> CalibrationDebugResult:
    service = CalibrationService(
        homography_enabled=enable_homography,
        homography_max_reprojection_error=max_error,
    )
    service.load_from_file(path)

    summary = service.summarize()
    mapped = service.map_point(x, y, method=method)

    return CalibrationDebugResult(
        calibration_id=str(summary.get("calibration_id") or "unknown"),
        point_count=int(summary.get("point_count") or 0),
        x=mapped.x,
        y=mapped.y,
        mapped_x=mapped.mapped_x,
        mapped_y=mapped.mapped_y,
        method=mapped.method,
        homography_enabled=bool(summary.get("homography_enabled")),
        homography_ready=bool(summary.get("homography_ready")),
        homography_method=summary.get("homography_method"),
        warnings=list(summary.get("warnings", [])),
    )


def print_result(result: CalibrationDebugResult, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(result.as_metadata(), indent=2, sort_keys=True))
        return

    print("RaiseTrack AI - Calibration Debug")
    print("=" * 34)
    print(f"calibration_id: {result.calibration_id}")
    print(f"point_count: {result.point_count}")
    print(f"input_point: x={result.x:g} y={result.y:g}")
    print(f"mapped_point: x={result.mapped_x:g} y={result.mapped_y:g}")
    print(f"method: {result.method}")
    print(f"homography_enabled: {str(result.homography_enabled).lower()}")
    print(f"homography_ready: {str(result.homography_ready).lower()}")
    print(f"homography_method: {result.homography_method}")
    print(f"warnings: {result.warnings}")
    print(f"privacy_mode: {result.privacy_mode}")
    print("CALIBRATION DEBUG COMPLETE")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run metadata-only calibration debug mapping.")
    parser.add_argument("--path", default="configs/calibration.example.json")
    parser.add_argument("--x", required=True, type=float)
    parser.add_argument("--y", required=True, type=float)
    parser.add_argument(
        "--method",
        choices=["auto", "identity_placeholder", "homography"],
        default="auto",
    )
    parser.add_argument("--enable-homography", action="store_true")
    parser.add_argument("--max-error", type=float, default=25.0)
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path).resolve()

    if args.max_error <= 0:
        print("[FAIL] --max-error must be greater than zero.", file=sys.stderr)
        return 1

    env_enable = _parse_bool_env("RAISETRACK_HOMOGRAPHY_ENABLED", default=False)
    enable_homography = bool(args.enable_homography or env_enable)

    try:
        result = run_calibration_debug(
            path=path,
            x=args.x,
            y=args.y,
            method=args.method,
            enable_homography=enable_homography,
            max_error=float(args.max_error),
        )
    except (CalibrationLoadError, ValueError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print_result(result, json_output=bool(args.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
