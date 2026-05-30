#!/usr/bin/env python3.11
"""Create a metadata-only live test zone JSON file for camera calibration."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_LEFT = 550.0
DEFAULT_TOP = 120.0
DEFAULT_RIGHT = 1780.0
DEFAULT_BOTTOM = 820.0


@dataclass(frozen=True)
class LiveZoneConfig:
    output: Path
    width: int
    height: int
    zone_id: str
    label: str
    left: float
    top: float
    right: float
    bottom: float


def build_zone_file(config: LiveZoneConfig) -> dict[str, Any]:
    _validate_config(config)
    return {
        "venue_id": "live-test-room",
        "venue_name": "Live Test Room",
        "camera_id": "live-cam-001",
        "coordinate_space": {
            "type": "image_pixel",
            "width": config.width,
            "height": config.height,
        },
        "zones": [
            {
                "zone_id": config.zone_id,
                "label": config.label,
                "type": "seat",
                "polygon": [
                    [config.left, config.top],
                    [config.right, config.top],
                    [config.right, config.bottom],
                    [config.left, config.bottom],
                ],
                "metadata": {
                    "purpose": "live_test_calibration",
                    "note": "wide_demo_zone_not_final_seating_map",
                    "recommended_camera": "iphone_continuity_or_webcam",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            }
        ],
    }


def write_live_test_zone(config: LiveZoneConfig) -> dict[str, Any]:
    data = build_zone_file(config)
    config.output.parent.mkdir(parents=True, exist_ok=True)
    config.output.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return data


def _validate_config(config: LiveZoneConfig) -> None:
    if config.width <= 0 or config.height <= 0:
        raise ValueError("width and height must be greater than zero.")
    if not config.zone_id.strip():
        raise ValueError("zone_id must be non-empty.")
    if not config.label.strip():
        raise ValueError("label must be non-empty.")
    if not (0 <= config.left < config.right <= config.width):
        raise ValueError("left/right must define a valid box inside the coordinate width.")
    if not (0 <= config.top < config.bottom <= config.height):
        raise ValueError("top/bottom must define a valid box inside the coordinate height.")


def _config_from_args(args: argparse.Namespace) -> LiveZoneConfig:
    return LiveZoneConfig(
        output=Path(args.output),
        width=int(args.width),
        height=int(args.height),
        zone_id=str(args.zone_id),
        label=str(args.label),
        left=float(args.left),
        top=float(args.top),
        right=float(args.right),
        bottom=float(args.bottom),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create a live test zone JSON file.")
    parser.add_argument("--output", required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--zone-id", default="live-test-zone")
    parser.add_argument("--label", default="Live Test Zone")
    parser.add_argument("--left", type=float, default=DEFAULT_LEFT)
    parser.add_argument("--top", type=float, default=DEFAULT_TOP)
    parser.add_argument("--right", type=float, default=DEFAULT_RIGHT)
    parser.add_argument("--bottom", type=float, default=DEFAULT_BOTTOM)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = _config_from_args(args)
    try:
        data = write_live_test_zone(config)
    except ValueError as exc:
        print(f"[FAIL] {exc}")
        return 1
    zone = data["zones"][0]
    print(
        "LIVE TEST ZONE CREATED "
        f"output={config.output} zone_id={zone['zone_id']} "
        f"coordinate_space={config.width}x{config.height}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
