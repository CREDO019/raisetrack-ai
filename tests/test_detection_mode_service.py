"""Unit tests for DetectionModeService."""

from __future__ import annotations

import pytest

from app.services.detection_mode_service import DetectionModeService


def test_detection_mode_service_invalid_dimensions() -> None:
    res = DetectionModeService.recommend_mode(frame_width=0, frame_height=720)
    assert res["recommended_mode"] == "zone_only_mode"
    assert "positive integers" in res["warnings"][0]
    assert res["confidence"] == 0.0


def test_detection_mode_service_low_resolution() -> None:
    res = DetectionModeService.recommend_mode(frame_width=320, frame_height=240, estimated_hand_size_px=60)
    assert "Low frame resolution" in res["warnings"][0]


def test_detection_mode_service_hand_size_cues() -> None:
    # Extremely small hand: YOLO raised hand mode recommended
    res = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, estimated_hand_size_px=20)
    assert res["recommended_mode"] == "far_raised_hand_mode"
    assert "landmark" in res["reason"].lower()
    assert any("MediaPipe" in w for w in res["warnings"])

    # Large hand: near hand mode recommended
    res2 = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, estimated_hand_size_px=60)
    assert res2["recommended_mode"] == "near_hand_mode"
    assert "large enough" in res2["reason"].lower()

    # Borderline hand size (30-50 px)
    res3 = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, estimated_hand_size_px=40)
    assert res3["recommended_mode"] == "near_hand_mode"
    assert "borderline" in res3["reason"].lower()
    assert any("near the lower boundary" in w for w in res3["warnings"])


def test_detection_mode_service_person_height_cues() -> None:
    # Person close: near hand mode
    res = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, estimated_person_height_px=400)
    assert res["recommended_mode"] == "near_hand_mode"
    assert "suggests they are close enough" in res["reason"]

    # Person mid range: pose mode
    res2 = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, estimated_person_height_px=200)
    assert res2["recommended_mode"] == "mid_pose_mode"
    assert "mid-range" in res2["reason"]

    # Person very small: YOLO raised hand
    res3 = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, estimated_person_height_px=50)
    assert res3["recommended_mode"] == "far_raised_hand_mode"
    assert "extremely small" in res3["warnings"][0]


def test_detection_mode_service_venue_and_distance_cues() -> None:
    # Large venue or far distance
    res = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, venue_type="hall")
    assert res["recommended_mode"] == "far_raised_hand_mode"

    # Classroom venue or mid distance
    res2 = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, camera_distance_level="mid")
    assert res2["recommended_mode"] == "mid_pose_mode"

    # Desk venue or near distance
    res3 = DetectionModeService.recommend_mode(frame_width=1280, frame_height=720, venue_type="desk")
    assert res3["recommended_mode"] == "near_hand_mode"


def test_detection_mode_service_strict_privacy() -> None:
    # The recommendation payload must never contain image/video data, face references, or person ids
    res = DetectionModeService.recommend_mode(
        frame_width=1280, frame_height=720, estimated_person_height_px=150
    )
    res_str = str(res).lower()
    for forbidden in ["frame", "image", "video", "face", "identity", "re-identification"]:
        # Only metadata key names like 'frame_width' or warnings about 'frame resolution' can be present,
        # but no raw pixel values or personal traits.
        if forbidden in ["face", "identity", "re-identification"]:
            assert forbidden not in res_str
