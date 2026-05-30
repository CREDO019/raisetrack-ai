#!/usr/bin/env python3.11
"""RaiseTrack AI - Check Field Pilot Report CLI.

Performs static verification on the generated field pilot report, ensuring Go/No-Go decisions,
privacy validations, and leak preventions are correctly implemented.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validates a field pilot report.")
    parser.add_argument("--path", type=str, required=True, help="Path to the generated report file.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report_path = Path(args.path)

    if not report_path.exists():
        print(f"Error: Report file not found at {args.path}", file=sys.stderr)
        return 1

    content = report_path.read_text(encoding="utf-8")
    content_lower = content.lower()

    # 1. Verify Go/No-Go decision exists and is valid
    decision_levels = [
        "ready_for_mvp_demo",
        "partial_ready_needs_camera_adjustment",
        "not_ready_use_pose_or_yolo_plan",
    ]
    has_valid_decision = any(level in content_lower for level in decision_levels)
    if not has_valid_decision:
        print("FAIL: No valid Go/No-Go decision level found in report.", file=sys.stderr)
        return 1

    # 2. Verify privacy confirmations exist
    if "privacy_confirmed" not in content_lower:
        print("FAIL: Missing 'privacy_confirmed' validation check.", file=sys.stderr)
        return 1

    # 3. Clean up allowed occurrences of keyword patterns for check
    check_content = content_lower
    check_content = check_content.replace("no_identity_tracking_confirmed", "")
    check_content = check_content.replace("frame_width", "")
    check_content = check_content.replace("frame_height", "")
    check_content = check_content.replace("frame width", "")
    check_content = check_content.replace("frame height", "")
    check_content = check_content.replace("frame resolution", "")
    check_content = check_content.replace("frame dimension", "")
    check_content = check_content.replace("frame size", "")
    check_content = check_content.replace("frame rate", "")
    check_content = check_content.replace("frames", "")

    # 4. Perform forbidden fields checks
    forbidden_words = [
        "image_path",
        "video_path",
        "base64",
        "token",
        "session_id",
        "ip_address",
        "face",
        "identity",
        "frame",
    ]

    found_violations = []
    for word in forbidden_words:
        if word in check_content:
            found_violations.append(word)

    if found_violations:
        print(f"FAIL: Forbidden field(s) or sensitive references detected: {found_violations}", file=sys.stderr)
        return 1

    # 5. Verify no personal names or identity tracking fields
    if "personal_name" in content_lower or "participant_id" in content_lower:
        print("FAIL: Personal data or identifier fields detected.", file=sys.stderr)
        return 1

    print("FIELD PILOT REPORT CHECK PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
