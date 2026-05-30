#!/usr/bin/env python3.11
"""Metadata-only coordinate alignment helper for live zone calibration."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_ROOT_DIR = Path(__file__).resolve().parents[1]
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))

from app.services.coordinate_mapper import CoordinateMapper  # noqa: E402


PRIVACY_MODE = "metadata_only_no_frame_storage"


@dataclass(frozen=True)
class ZoneAlignmentDebugResult:
    original_x: float
    original_y: float
    mapped_x: float
    mapped_y: float
    source_width: float
    source_height: float
    target_width: float
    target_height: float
    scale_x: float
    scale_y: float
    coordinate_mapped: bool
    hit_test: dict[str, Any] | None = None
    privacy_mode: str = PRIVACY_MODE

    def as_metadata(self) -> dict[str, Any]:
        return asdict(self)


def run_alignment_debug(
    *,
    x: float,
    y: float,
    frame_width: float,
    frame_height: float,
    zone_width: float,
    zone_height: float,
    clamp: bool = False,
    base_url: str | None = None,
) -> ZoneAlignmentDebugResult:
    mapping = CoordinateMapper.map_point(
        x=x,
        y=y,
        source_width=frame_width,
        source_height=frame_height,
        target_width=zone_width,
        target_height=zone_height,
        clamp=clamp,
    )
    hit_test = _hit_test(base_url, mapping.mapped_x, mapping.mapped_y) if base_url else None
    return ZoneAlignmentDebugResult(
        original_x=mapping.original_x,
        original_y=mapping.original_y,
        mapped_x=mapping.mapped_x,
        mapped_y=mapping.mapped_y,
        source_width=float(frame_width),
        source_height=float(frame_height),
        target_width=float(zone_width),
        target_height=float(zone_height),
        scale_x=mapping.scale_x,
        scale_y=mapping.scale_y,
        coordinate_mapped=mapping.coordinate_mapped,
        hit_test=hit_test,
    )


def _hit_test(base_url: str, x: float, y: float) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/zones/hit-test"
    payload = json.dumps({"x": x, "y": y}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            body = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            body = {"detail": raw[:200]}
        return {"error": True, "status": exc.code, "body": body}
    except (urllib.error.URLError, OSError) as exc:
        return {"error": True, "message": str(exc)}


def print_result(result: ZoneAlignmentDebugResult, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(result.as_metadata(), indent=2, sort_keys=True))
        return

    print("RaiseTrack AI - Zone Alignment Debug")
    print("=" * 42)
    print(f"privacy_mode: {result.privacy_mode}")
    print(f"original: x={result.original_x:g} y={result.original_y:g}")
    print(f"mapped: x={result.mapped_x:.2f} y={result.mapped_y:.2f}")
    print(f"scale_x={result.scale_x:.4f} scale_y={result.scale_y:.4f}")
    print(f"coordinate_mapped={result.coordinate_mapped}")
    if result.hit_test is not None:
        print(f"hit_test={json.dumps(result.hit_test, sort_keys=True)}")
    print("ZONE ALIGNMENT DEBUG COMPLETE")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Map hand point coordinates into zone coordinate space.")
    parser.add_argument("--x", type=float, required=True)
    parser.add_argument("--y", type=float, required=True)
    parser.add_argument("--frame-width", type=float, required=True)
    parser.add_argument("--frame-height", type=float, required=True)
    parser.add_argument("--zone-width", type=float, required=True)
    parser.add_argument("--zone-height", type=float, required=True)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--clamp", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_alignment_debug(
            x=args.x,
            y=args.y,
            frame_width=args.frame_width,
            frame_height=args.frame_height,
            zone_width=args.zone_width,
            zone_height=args.zone_height,
            clamp=bool(args.clamp),
            base_url=args.base_url,
        )
    except ValueError as exc:
        print(f"[FAIL] {exc}")
        return 1
    print_result(result, json_output=bool(args.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
