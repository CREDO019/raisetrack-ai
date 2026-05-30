#!/usr/bin/env python3.11
"""RaiseTrack AI - Estimate Detection Scale CLI Utility.

Evaluates given frame dimensions and estimated person/hand pixel heights to suggest optimal
detection mode and multi-scale strategies for large halls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add project root to sys.path to allow importing app service
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from app.services.detection_mode_service import DetectionModeService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Estimate optimal detection scale & mode recommendation for large halls."
    )
    parser.add_argument("--frame-width", type=int, required=True, help="Frame width in pixels.")
    parser.add_argument("--frame-height", type=int, required=True, help="Frame height in pixels.")
    parser.add_argument("--person-height-px", type=int, default=None, help="Approximate person height in pixels.")
    parser.add_argument("--hand-size-px", type=int, default=None, help="Approximate hand size in pixels.")
    parser.add_argument("--venue-type", type=str, default=None, choices=["desk", "classroom", "hall", "theater"], help="Type of physical venue.")
    parser.add_argument("--camera-distance-level", type=str, default=None, choices=["near", "mid", "far"], help="Camera physical distance level.")
    parser.add_argument("--json", action="store_true", help="Output result as pure JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    recommendation = DetectionModeService.recommend_mode(
        frame_width=args.frame_width,
        frame_height=args.frame_height,
        estimated_person_height_px=args.person_height_px,
        estimated_hand_size_px=args.hand_size_px,
        venue_type=args.venue_type,
        camera_distance_level=args.camera_distance_level,
    )

    if args.json:
        print(json.dumps(recommendation, indent=2))
    else:
        print("==================================================")
        print("   RaiseTrack AI - DETECTION SCALE ESTIMATOR      ")
        print("==================================================")
        print(f"Frame Scale:        {args.frame_width}x{args.frame_height}")
        print(f"Est. Person Height: {args.person_height_px if args.person_height_px is not None else 'N/A'} px")
        print(f"Est. Hand Size:     {args.hand_size_px if args.hand_size_px is not None else 'N/A'} px")
        print(f"Venue Type:         {args.venue_type if args.venue_type else 'N/A'}")
        print(f"Camera Distance:    {args.camera_distance_level if args.camera_distance_level else 'N/A'}")
        print("--------------------------------------------------")
        print(f"RECOMMENDED MODE:   {recommendation['recommended_mode']}")
        print(f"Reasoning:          {recommendation['reason']}")
        print(f"Confidence:         {recommendation['confidence']:.2f}")
        print("--------------------------------------------------")
        if recommendation["warnings"]:
            print("WARNINGS & LIMITATIONS:")
            for warning in recommendation["warnings"]:
                print(f"  - {warning}")
        else:
            print("No warnings or limitations detected.")
        print("==================================================")

    # Required output completion marker
    print("ESTIMATE DETECTION SCALE COMPLETE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
