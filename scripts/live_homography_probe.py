#!/usr/bin/env python3.11
"""Metadata-only homography + zone hit probe without camera/frame output."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_ROOT_DIR = Path(__file__).resolve().parents[1]
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from app.services.calibration_service import CalibrationLoadError, CalibrationService  # noqa: E402
from app.services.detection_adapter import DetectionObservation  # noqa: E402
from app.services.detection_pipeline import DetectionPipeline  # noqa: E402
from app.services.event_state_machine import HandRaiseStateMachine  # noqa: E402
from app.services.mock_detection_adapter import FakeDetectionAdapter  # noqa: E402
from app.services.queue_service import QueueService  # noqa: E402
from app.services.zone_service import ZoneLoadError, ZoneService  # noqa: E402


class _NoCameraService:
    def is_running(self) -> bool:
        return False

    def read_frame(self):
        return None


@dataclass(frozen=True)
class LiveHomographyProbeResult:
    x: float
    y: float
    scale_mapped_x: float
    scale_mapped_y: float
    homography_mapped_x: float | None
    homography_mapped_y: float | None
    mapped_x: float
    mapped_y: float
    zone_hit: bool
    zone_id: str | None
    mapping_method: str
    homography_enabled: bool
    homography_ready: bool
    coordinate_space_mismatch: bool
    privacy_mode: str = "metadata_only_no_frame_storage"

    def as_metadata(self) -> dict[str, Any]:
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


def run_live_homography_probe(
    *,
    calibration_path: Path,
    zones_path: Path,
    x: float,
    y: float,
    enable_homography: bool,
) -> LiveHomographyProbeResult:
    zone_service = ZoneService.from_file(zones_path)
    calibration_service = CalibrationService.from_file(
        calibration_path,
        homography_enabled=enable_homography,
    )
    mapping_summary = calibration_service.mapping_summary()
    coordinate_space = mapping_summary.get("coordinate_space") or {}
    frame_width = coordinate_space.get("width")
    frame_height = coordinate_space.get("height")
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)

    pipeline = DetectionPipeline(
        camera_service=_NoCameraService(),
        zone_service=zone_service,
        event_state_machine=machine,
        queue_service=QueueService(state_machine=machine),
        calibration_service=calibration_service,
        fake_adapter=FakeDetectionAdapter(),
        mediapipe_adapter=None,
    )
    observation = DetectionObservation(
        source="live_homography_probe",
        mode="point",
        zone_id=None,
        x=float(x),
        y=float(y),
        hand_raised=True,
        confidence=1.0,
        metadata={"frame_width": frame_width, "frame_height": frame_height},
    )
    response = pipeline.run_once(adapter_name="fake", observations=[observation])
    if not response.results:
        raise RuntimeError("Pipeline returned no point result.")

    item = response.results[0]
    metadata = item.observation.metadata
    return LiveHomographyProbeResult(
        x=float(metadata.get("original_x", x)),
        y=float(metadata.get("original_y", y)),
        scale_mapped_x=float(metadata.get("scale_mapped_x", x)),
        scale_mapped_y=float(metadata.get("scale_mapped_y", y)),
        homography_mapped_x=_optional_float(metadata.get("homography_mapped_x")),
        homography_mapped_y=_optional_float(metadata.get("homography_mapped_y")),
        mapped_x=float(metadata.get("mapped_x", x)),
        mapped_y=float(metadata.get("mapped_y", y)),
        zone_hit=bool(item.zone_hit.hit),
        zone_id=item.zone_hit.zone_id,
        mapping_method=str(metadata.get("mapping_method", "identity")),
        homography_enabled=bool(metadata.get("homography_enabled", False)),
        homography_ready=bool(metadata.get("homography_ready", False)),
        coordinate_space_mismatch=bool(metadata.get("coordinate_space_mismatch", False)),
    )


def print_result(result: LiveHomographyProbeResult, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(result.as_metadata(), indent=2, sort_keys=True))
        return

    mapped = (
        "n/a"
        if result.homography_mapped_x is None or result.homography_mapped_y is None
        else f"x={result.homography_mapped_x:.6f} y={result.homography_mapped_y:.6f}"
    )
    print("RaiseTrack AI - Live Homography Probe")
    print("=" * 36)
    print(f"input_point: x={result.x:g} y={result.y:g}")
    print(f"homography_mapped_point: {mapped}")
    print(f"zone_hit: {str(result.zone_hit).lower()}")
    print(f"zone_id: {result.zone_id}")
    print(f"mapping_method: {result.mapping_method}")
    print(f"homography_enabled: {str(result.homography_enabled).lower()}")
    print(f"homography_ready: {str(result.homography_ready).lower()}")
    print(f"coordinate_space_mismatch: {str(result.coordinate_space_mismatch).lower()}")
    print(f"privacy_mode: {result.privacy_mode}")
    print("LIVE HOMOGRAPHY PROBE COMPLETE")


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run metadata-only live homography probe.")
    parser.add_argument("--calibration", default="configs/calibration.homography.example.json")
    parser.add_argument("--zones", default="app/data/zones.live_test.example.json")
    parser.add_argument("--x", required=True, type=float)
    parser.add_argument("--y", required=True, type=float)
    parser.add_argument("--enable-homography", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    env_enable = _parse_bool_env("RAISETRACK_HOMOGRAPHY_ENABLED", default=False)
    enable_homography = bool(args.enable_homography or env_enable)

    try:
        result = run_live_homography_probe(
            calibration_path=Path(args.calibration).resolve(),
            zones_path=Path(args.zones).resolve(),
            x=args.x,
            y=args.y,
            enable_homography=enable_homography,
        )
    except (CalibrationLoadError, ZoneLoadError, RuntimeError, ValueError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print_result(result, json_output=bool(args.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
