#!/usr/bin/env python3.11
"""RaiseTrack AI - Field Validation Plan CLI Utility.

Reads a field validation configuration JSON and prints the calculated test distances, success thresholds,
and checklist summary.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generates field validation test plan from JSON config."
    )
    parser.add_argument(
        "--config",
        type=str,
        default="configs/field_validation.example.json",
        help="Path to field validation JSON config.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as pure JSON.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config_path = Path(args.config)

    if not config_path.exists():
        print(f"Error: Config file not found at {args.config}", file=sys.stderr)
        return 1

    try:
        with config_path.open(encoding="utf-8") as f:
            config = json.load(f)
    except Exception as exc:
        print(f"Error parsing JSON: {exc}", file=sys.stderr)
        return 1

    # Security check: Ensure privacy mode is correct
    if config.get("privacy_mode") != "metadata_only_no_frame_storage":
        print("Error: privacy_mode must be 'metadata_only_no_frame_storage'", file=sys.stderr)
        return 1

    # Validate mandatory keys
    required_keys = ["venue_type", "camera_source", "frame_width", "frame_height", "target_fps"]
    for key in required_keys:
        if key not in config:
            print(f"Error: Missing required config key: '{key}'", file=sys.stderr)
            return 1

    if args.json:
        # Format output as pure JSON (excluding binary frame references or credentials)
        output = {
            "venue_type": config["venue_type"],
            "camera_source": config["camera_source"],
            "resolution": f"{config['frame_width']}x{config['frame_height']}",
            "target_fps": config["target_fps"],
            "test_distances_m": config.get("test_distances_m", []),
            "success_thresholds": config.get("success_thresholds", {}),
            "privacy_mode": config["privacy_mode"],
        }
        print(json.dumps(output, indent=2))
    else:
        print("==================================================")
        print("     RaiseTrack AI - FIELD VALIDATION PLAN        ")
        print("==================================================")
        print(f"Venue Type:        {config['venue_type']}")
        print(f"Camera Source:      {config['camera_source']}")
        print(f"Resolution/FPS:     {config['frame_width']}x{config['frame_height']} @ {config['target_fps']} FPS")
        print(f"Test Distances (m): {', '.join(map(str, config.get('test_distances_m', [])))}")
        print("--------------------------------------------------")
        print("SUCCESS THRESHOLDS:")
        thresholds = config.get("success_thresholds", {})
        for k, v in thresholds.items():
            print(f"  - {k}: {v}px")
        print("--------------------------------------------------")
        print("CHECKLIST SUMMARY:")
        print("  [ ] Verify camera source index starts up correctly.")
        print("  [ ] Test preview FPS stability under local-only session.")
        print("  [ ] Perform distance tests (1m, 2m, 3m, 5m, 8m).")
        print("  [ ] Confirm coordinate mapping and zone hit accuracy.")
        print("  [ ] Verify raw legacy endpoints return 404.")
        print("==================================================")

    # Required output completion marker
    print("FIELD VALIDATION PLAN READY")
    return 0


if __name__ == "__main__":
    sys.exit(main())
