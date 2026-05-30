from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from app.services.calibration_service import CalibrationService
from app.services.detection_adapter import DetectionObservation
from app.services.detection_pipeline import DetectionPipeline
from app.services.event_state_machine import HandRaiseStateMachine
from app.services.mock_detection_adapter import FakeDetectionAdapter
from app.services.queue_service import QueueService
from app.services.zone_service import ZoneService


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


def _assert_no_forbidden_keys(value: Any) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


class _CameraRunningSingleFrame:
    def __init__(self) -> None:
        self._frames = [object()]

    def is_running(self) -> bool:
        return True

    def read_frame(self):
        if not self._frames:
            return None
        return self._frames.pop(0)


def _build_pipeline(
    *,
    homography_enabled: bool,
    zones_path: Path,
    observation: DetectionObservation,
) -> DetectionPipeline:
    zone_service = ZoneService.from_file(zones_path)
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    queue_service = QueueService(state_machine=machine)
    calibration_service = CalibrationService.from_file(
        Path("configs/calibration.homography.example.json"),
        homography_enabled=homography_enabled,
    )
    fake_adapter = FakeDetectionAdapter(seed_observations=[observation])
    return DetectionPipeline(
        camera_service=_CameraRunningSingleFrame(),
        zone_service=zone_service,
        event_state_machine=machine,
        queue_service=queue_service,
        calibration_service=calibration_service,
        fake_adapter=fake_adapter,
        mediapipe_adapter=None,
    )


def test_homography_disabled_keeps_scale_identity_behavior() -> None:
    observation = DetectionObservation(
        source="fake_adapter",
        mode="point",
        zone_id=None,
        x=225,
        y=225,
        hand_raised=True,
        confidence=0.9,
        metadata={"frame_width": 1920, "frame_height": 1080},
    )
    pipeline = _build_pipeline(
        homography_enabled=False,
        zones_path=Path("app/data/zones.example.json"),
        observation=observation,
    )
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is True
    metadata = result.results[0].observation.metadata
    assert metadata["mapping_method"] == "scale"
    assert metadata["homography_enabled"] is False
    assert metadata["homography_ready"] is False
    assert metadata["mapped_x"] == pytest.approx(150.0)
    assert metadata["mapped_y"] == pytest.approx(150.0)


def test_homography_enabled_ready_uses_homography_mapping() -> None:
    observation = DetectionObservation(
        source="fake_adapter",
        mode="point",
        zone_id=None,
        x=225,
        y=225,
        hand_raised=True,
        confidence=0.9,
        metadata={"frame_width": 1920, "frame_height": 1080},
    )
    pipeline = _build_pipeline(
        homography_enabled=True,
        zones_path=Path("app/data/zones.example.json"),
        observation=observation,
    )
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is True
    metadata = result.results[0].observation.metadata
    assert metadata["mapping_method"] == "homography"
    assert metadata["scale_mapped_x"] == pytest.approx(225.0)
    assert metadata["scale_mapped_y"] == pytest.approx(225.0)
    assert metadata["homography_mapped_x"] == pytest.approx(150.0, abs=0.1)
    assert metadata["homography_mapped_y"] == pytest.approx(150.0, abs=0.1)
    assert metadata["coordinate_space_mismatch"] is False


def test_homography_mismatch_warns_and_falls_back_for_zone_hit() -> None:
    observation = DetectionObservation(
        source="fake_adapter",
        mode="point",
        zone_id=None,
        x=600,
        y=150,
        hand_raised=True,
        confidence=0.9,
        metadata={"frame_width": 1920, "frame_height": 1080},
    )
    pipeline = _build_pipeline(
        homography_enabled=True,
        zones_path=Path("app/data/zones.live_test.example.json"),
        observation=observation,
    )
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is True
    assert result.results[0].zone_hit.zone_id == "live-test-zone"
    metadata = result.results[0].observation.metadata
    assert metadata["coordinate_space_mismatch"] is True
    assert metadata["mapping_method"] == "identity"
    assert metadata["homography_mapped_x"] == pytest.approx(400.0, abs=0.2)
    assert metadata["homography_mapped_y"] == pytest.approx(100.0, abs=0.2)
    assert metadata["mapped_x"] == pytest.approx(600.0, abs=0.01)
    assert metadata["mapped_y"] == pytest.approx(150.0, abs=0.01)


def test_homography_pipeline_metadata_is_media_free() -> None:
    observation = DetectionObservation(
        source="fake_adapter",
        mode="point",
        zone_id=None,
        x=225,
        y=225,
        hand_raised=True,
        confidence=0.9,
    )
    pipeline = _build_pipeline(
        homography_enabled=True,
        zones_path=Path("app/data/zones.example.json"),
        observation=observation,
    )
    result = pipeline.run_once(adapter_name="fake")

    payload = result.model_dump(mode="json")
    _assert_no_forbidden_keys(payload)

