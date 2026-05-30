#!/usr/bin/env python3.11
"""RaiseTrack AI - Field Readiness Score CLI Utility.

Evaluates given numeric validation measurements and returns a pilot readiness score (0-100),
readiness level, and safety warnings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add project root to sys.path to allow importing app service
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from app.services.detection_mode_service import DetectionModeService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculates field pilot readiness score from validation metrics."
    )
    parser.add_argument("--frame-width", type=int, required=True, help="Frame width in pixels.")
    parser.add_argument("--frame-height", type=int, required=True, help="Frame height in pixels.")
    parser.add_argument("--person-height-px", type=int, required=True, help="Estimated person height in pixels.")
    parser.add_argument("--hand-size-px", type=int, required=True, help="Estimated hand size in pixels.")
    parser.add_argument("--zone-hit", type=str, default="true", choices=["true", "false"], help="Zone hit test success.")
    parser.add_argument("--queue-hit", type=str, default="true", choices=["true", "false"], help="Queue registration success.")
    parser.add_argument("--preview-fps", type=int, default=30, help="Preview stream actual FPS.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    # Convert string boolean args
    zone_hit_bool = args.zone_hit == "true"
    queue_hit_bool = args.queue_hit == "true"

    # Call DetectionModeService to get mode recommendation
    rec_data = DetectionModeService.recommend_mode(
        frame_width=args.frame_width,
        frame_height=args.frame_height,
        estimated_person_height_px=args.person_height_px,
        estimated_hand_size_px=args.hand_size_px,
    )

    # Calculate readiness score (starts at 100)
    score = 100
    warnings = []

    # 1. Evaluate hand size thresholds
    if args.hand_size_px >= 50:
        pass
    elif 30 <= args.hand_size_px < 50:
        score -= 15
        warnings.append("Estimated hand size is borderline (30-50px). MediaPipe tracking might be jittery.")
    else:
        score -= 40
        warnings.append("Hand size is below 30px. MediaPipe Hands landmark extraction is physically impossible.")

    # 2. Evaluate preview FPS
    if args.preview_fps < 10:
        score -= 20
        warnings.append("Extremely low preview FPS. Operator panel UI latency will be severe.")
    elif 10 <= args.preview_fps < 20:
        score -= 10
        warnings.append("Moderate preview FPS. Akıcılık modu may need adjustment.")

    # 3. Evaluate zone hit success
    if not zone_hit_bool:
        score -= 25
        warnings.append("Zone hit test failed. Calibration point homography or zone coordinates need realignment.")

    # 4. Evaluate queue hit success
    if not queue_hit_bool:
        score -= 30
        warnings.append("Queue registration failed. State machine did not emit raise_started event.")

    # Clamp score
    score = max(0, min(100, score))

    # Determine readiness level
    if score >= 80:
        level = "READY_FOR_MVP_DEMO"
    elif 50 <= score < 80:
        level = "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT"
    else:
        level = "NOT_READY_USE_POSE_OR_YOLO_PLAN"

    print("==================================================")
    print("     RaiseTrack AI - FIELD READINESS SCORE        ")
    print("==================================================")
    print(f"Readiness Score:  {score} / 100")
    print(f"Readiness Level:  {level}")
    print(f"Recommended Mode: {rec_data['recommended_mode']}")
    print(f"Mode Reasoning:   {rec_data['reason']}")
    print("--------------------------------------------------")
    if warnings:
        print("PILOT WARNINGS & ADJUSTMENTS:")
        for w in warnings:
            print(f"  - {w}")
    else:
        print("Saha pilotu için tüm metrikler mükemmel durumda!")
    print("==================================================")

    # Required output completion marker
    print("FIELD READINESS SCORE COMPLETE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
