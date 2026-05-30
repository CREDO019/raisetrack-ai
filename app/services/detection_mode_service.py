"""Service to evaluate numeric visual scale cues and recommend optimal detection modes."""

from __future__ import annotations

from typing import Any


class DetectionModeService:
    """Evaluates frame dimensions and estimated element sizes to recommend optimal detection modes.

    This service is metadata-only and operates strictly on numeric cues without reading frame arrays.
    """

    @classmethod
    def recommend_mode(
        cls,
        frame_width: int,
        frame_height: int,
        estimated_person_height_px: int | None = None,
        estimated_hand_size_px: int | None = None,
        venue_type: str | None = None,
        camera_distance_level: str | None = None,
    ) -> dict[str, Any]:
        """Calculates recommended detection mode, reasoning, confidence, and visual scale warnings."""
        warnings: list[str] = []

        # Validate basic dimensions
        if frame_width <= 0 or frame_height <= 0:
            return {
                "recommended_mode": "zone_only_mode",
                "reason": "Invalid frame dimensions provided.",
                "confidence": 0.0,
                "warnings": ["Frame width and height must be positive integers."],
            }

        if frame_width < 640 or frame_height < 480:
            warnings.append("Low frame resolution may significantly reduce detection quality.")

        # Lowercase string parameters for normalization
        venue = venue_type.strip().lower() if venue_type else None
        distance = camera_distance_level.strip().lower() if camera_distance_level else None

        recommended_mode = "near_hand_mode"
        reason = "Defaulting to close-range hand detection."
        confidence = 0.8

        # 1. Evaluate by specific estimated hand size pixel count
        if estimated_hand_size_px is not None:
            if estimated_hand_size_px < 30:
                recommended_mode = "far_raised_hand_mode"
                reason = f"Hand size is extremely small ({estimated_hand_size_px}px). Hand landmarks cannot be extracted reliably by MediaPipe."
                confidence = 0.9
                warnings.append("MediaPipe Hands will likely fail or drop landmarks due to insufficient pixel size.")
            elif estimated_hand_size_px >= 50:
                recommended_mode = "near_hand_mode"
                reason = f"Hand size is large enough ({estimated_hand_size_px}px) for detailed MediaPipe landmark extraction."
                confidence = 0.95
            else:
                # 30-50 px range
                recommended_mode = "near_hand_mode"
                reason = f"Hand size is borderline ({estimated_hand_size_px}px). MediaPipe Hands is recommended but might drop frames."
                confidence = 0.7
                warnings.append("Hand size is near the lower boundary of MediaPipe's stable tracking range.")

        # 2. Evaluate by estimated person height in pixels
        elif estimated_person_height_px is not None:
            if estimated_person_height_px > 300:
                recommended_mode = "near_hand_mode"
                reason = f"Estimated person height ({estimated_person_height_px}px) suggests they are close enough to the camera for detailed hand tracking."
                confidence = 0.9
            elif 100 <= estimated_person_height_px <= 300:
                recommended_mode = "mid_pose_mode"
                reason = f"Estimated person height ({estimated_person_height_px}px) is in the mid-range. Pose estimation or wrist-over-shoulder is recommended."
                confidence = 0.85
            else:
                recommended_mode = "far_raised_hand_mode"
                reason = f"Estimated person height ({estimated_person_height_px}px) is very small. Direct object-level raised hand classification is required."
                confidence = 0.8
                warnings.append("Visual size of target persons is extremely small. Hand landmark tracking is physically impossible.")

        # 3. Fallback to physical venue configuration descriptors
        elif distance or venue:
            if distance == "far" or venue == "hall" or venue == "theater":
                recommended_mode = "far_raised_hand_mode"
                reason = "Large venue or far-range layout requested. A YOLO-based raised hand or person detector is required."
                confidence = 0.75
            elif distance == "mid" or venue == "classroom":
                recommended_mode = "mid_pose_mode"
                reason = "Classroom or mid-range layout requested. An interactive wrist-over-shoulder pose detection is recommended."
                confidence = 0.75
            elif distance == "near" or venue == "desk":
                recommended_mode = "near_hand_mode"
                reason = "Desk or close-range layout requested. Standard MediaPipe Hand tracking is perfectly suited."
                confidence = 0.85

        # Add generic MVP state warnings
        if recommended_mode == "far_raised_hand_mode":
            warnings.append("YOLO Raised Hand detector is currently at planning stage. Existing pipeline will fallback to manual/mock zone triggers.")
        elif recommended_mode == "mid_pose_mode":
            warnings.append("Pose-based wrist-over-shoulder heuristic is currently at planning stage. Pipeline will fallback to close-range mode.")

        return {
            "recommended_mode": recommended_mode,
            "reason": reason,
            "confidence": confidence,
            "warnings": warnings,
        }
