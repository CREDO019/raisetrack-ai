from datetime import datetime, timezone
from pathlib import Path

from app.services.calibration_service import CalibrationService
from app.services.detection_adapter import DetectionObservation
from app.services.detection_pipeline import DetectionPipeline
from app.services.event_state_machine import HandRaiseStateMachine
from app.services.mock_detection_adapter import FakeDetectionAdapter
from app.services.queue_service import QueueService
from app.services.zone_service import ZoneService


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def _sample_bbox() -> dict[str, float]:
    return {
        "x": 120.0,
        "y": 110.0,
        "width": 60.0,
        "height": 80.0,
        "x_min": 120.0,
        "y_min": 110.0,
        "x_max": 180.0,
        "y_max": 190.0,
    }


class FakeCameraService:
    def __init__(self, *, running: bool, frames: list[object | None]):
        self._running = running
        self._frames = list(frames)

    def is_running(self) -> bool:
        return self._running

    def read_frame(self):
        if not self._frames:
            return None
        return self._frames.pop(0)


class UnavailableMediaPipeAdapter:
    name = "mediapipe-hand-adapter"
    version = "0.1.0"

    def __init__(self, message: str = "MediaPipe unavailable in test adapter"):
        self.message = message

    def get_status(self):
        return {
            "name": self.name,
            "version": self.version,
            "available": False,
            "message": self.message,
            "privacy_mode": "metadata_only_no_frame_storage",
        }

    def process_frame(self, frame, observed_at=None):
        _ = frame
        _ = observed_at
        return []


def _build_pipeline(
    *,
    running: bool,
    frames: list[object | None],
    fake_observations: list[DetectionObservation] | None = None,
    mediapipe_adapter=None,
    zones_path: Path | None = None,
    calibration_service: CalibrationService | None = None,
) -> DetectionPipeline:
    zone_service = ZoneService.from_file(zones_path or Path("app/data/zones.example.json"))
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    queue_service = QueueService(state_machine=machine)
    fake_adapter = FakeDetectionAdapter(seed_observations=fake_observations or [])
    return DetectionPipeline(
        camera_service=FakeCameraService(running=running, frames=frames),
        zone_service=zone_service,
        event_state_machine=machine,
        queue_service=queue_service,
        calibration_service=calibration_service or CalibrationService(),
        fake_adapter=fake_adapter,
        mediapipe_adapter=mediapipe_adapter,
    )


def test_pipeline_camera_not_running_returns_controlled_result():
    pipeline = _build_pipeline(running=False, frames=[object()])
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is False
    assert result.frame_processed is False
    assert result.reason == "camera_not_running"


def test_pipeline_running_camera_but_frame_unavailable():
    pipeline = _build_pipeline(running=True, frames=[None])
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is False
    assert result.frame_processed is False
    assert result.reason == "frame_unavailable"


def test_pipeline_fake_adapter_no_observations():
    pipeline = _build_pipeline(running=True, frames=[object()], fake_observations=[])
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is False
    assert result.frame_processed is True
    assert result.observation_count == 0
    assert result.reason == "no_observations"


def test_pipeline_fake_point_observation_hits_zone_and_creates_candidate():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="point",
                zone_id=None,
                x=150,
                y=150,
                hand_raised=True,
                confidence=0.9,
                metadata={"bbox": _sample_bbox(), "frame_width": 1280, "frame_height": 720},
            )
        ],
    )
    result = pipeline.run_once(
        adapter_name="fake",
        observed_at=datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc),
    )

    assert result.accepted is True
    assert result.results[0].accepted is True
    assert result.results[0].zone_hit.zone_id == "seat-a1"
    assert result.results[0].event is not None
    assert result.results[0].event.state == "CANDIDATE"
    assert result.results[0].observation.metadata["coordinate_mapped"] is False
    overlay = result.results[0].overlay
    assert overlay is not None
    assert overlay.has_detection is True
    assert overlay.bbox is not None
    assert overlay.bbox.model_dump() == _sample_bbox()
    assert overlay.center is not None
    assert overlay.center.x == 150
    assert overlay.center.y == 150
    assert overlay.mapped_center is not None
    assert overlay.mapped_center.x == 150
    assert overlay.mapped_center.y == 150
    assert overlay.zone_hit is True
    assert overlay.zone_id == "seat-a1"
    assert overlay.hand_raised is True
    assert overlay.confidence == 0.9
    assert overlay.mapping_method == "identity"


def test_pipeline_maps_frame_coordinates_before_zone_hit():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="point",
                zone_id=None,
                x=225,
                y=225,
                hand_raised=True,
                confidence=0.9,
                metadata={"frame_width": 1920, "frame_height": 1080},
            )
        ],
    )
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is True
    assert result.results[0].zone_hit.zone_id == "seat-a1"
    metadata = result.results[0].observation.metadata
    assert metadata["original_x"] == 225
    assert metadata["original_y"] == 225
    assert metadata["scale_mapped_x"] == 150
    assert metadata["scale_mapped_y"] == 150
    assert metadata["homography_mapped_x"] is None
    assert metadata["homography_mapped_y"] is None
    assert metadata["mapped_x"] == 150
    assert metadata["mapped_y"] == 150
    assert metadata["mapping_method"] == "scale"
    assert metadata["homography_enabled"] is False
    assert metadata["homography_ready"] is False
    assert metadata["coordinate_space_mismatch"] is False
    assert metadata["source_width"] == 1920
    assert metadata["source_height"] == 1080
    assert metadata["target_width"] == 1280
    assert metadata["target_height"] == 720
    assert metadata["coordinate_mapped"] is True
    overlay = result.results[0].overlay
    assert overlay is not None
    assert overlay.mapped_center is not None
    assert overlay.mapped_center.x == 150
    assert overlay.mapped_center.y == 150
    assert overlay.mapping_method == "scale"


def test_pipeline_fake_zone_id_observation_creates_candidate():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="zone_id",
                zone_id="seat-a1",
                x=None,
                y=None,
                hand_raised=True,
                confidence=0.9,
            )
        ],
    )
    result = pipeline.run_once(
        adapter_name="fake",
        observed_at=datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc),
    )

    assert result.accepted is True
    assert result.results[0].accepted is True
    assert result.results[0].event is not None
    assert result.results[0].event.state == "CANDIDATE"


def test_pipeline_point_outside_zone_does_not_create_event():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="point",
                zone_id=None,
                x=1200,
                y=700,
                hand_raised=True,
                confidence=0.9,
            )
        ],
    )
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is False
    assert result.results[0].accepted is False
    assert result.results[0].reason == "zone_not_found"
    assert result.results[0].event is None
    overlay = result.results[0].overlay
    assert overlay is not None
    assert overlay.zone_hit is False
    assert overlay.zone_id is None
    assert overlay.mapped_center is not None


def test_pipeline_point_in_ignore_zone_does_not_create_event():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="point",
                zone_id=None,
                x=10,
                y=10,
                hand_raised=True,
                confidence=0.9,
            )
        ],
    )
    result = pipeline.run_once(adapter_name="fake")

    assert result.accepted is False
    assert result.results[0].accepted is False
    assert result.results[0].reason == "ignore_zone"
    assert result.results[0].event is None


def test_pipeline_two_runs_activate_request_and_update_queue():
    observation = DetectionObservation(
        source="fake_adapter",
        mode="point",
        zone_id=None,
        x=150,
        y=150,
        hand_raised=True,
        confidence=0.95,
    )
    pipeline = _build_pipeline(
        running=True,
        frames=[object(), object()],
        fake_observations=[observation],
    )

    first = pipeline.run_once(
        adapter_name="fake",
        observed_at=datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc),
    )
    second = pipeline.run_once(
        adapter_name="fake",
        observed_at=datetime(2026, 5, 23, 10, 0, 1, 600000, tzinfo=timezone.utc),
    )

    assert first.results[0].event is not None
    assert first.results[0].event.state == "CANDIDATE"
    assert second.results[0].event is not None
    assert second.results[0].event.state == "ACTIVE_REQUEST"
    assert second.queue.count == 1
    assert second.queue.items[0].zone_id == "seat-a1"


def test_pipeline_response_contains_no_media_fields():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="point",
                zone_id=None,
                x=150,
                y=150,
                hand_raised=True,
                confidence=0.9,
            )
        ],
    )
    result = pipeline.run_once(adapter_name="fake")
    _assert_no_forbidden_keys(result.model_dump(mode="json"))


def test_pipeline_overlay_contains_no_forbidden_raw_fields():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        fake_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="point",
                zone_id=None,
                x=150,
                y=150,
                hand_raised=True,
                confidence=0.9,
                metadata={
                    "bbox": _sample_bbox(),
                    "frame_width": 1280,
                    "frame_height": 720,
                    "token": "should-not-be-copied",
                    "session_id": "should-not-be-copied",
                },
            )
        ],
    )

    result = pipeline.run_once(adapter_name="fake")
    overlay = result.results[0].overlay
    assert overlay is not None
    payload = overlay.model_dump(mode="json")
    _assert_no_forbidden_keys(payload)
    assert "token" not in str(payload).lower()
    assert "session" not in str(payload).lower()


def test_pipeline_mediapipe_unavailable_returns_controlled_result():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        mediapipe_adapter=UnavailableMediaPipeAdapter(),
    )
    result = pipeline.run_once(adapter_name="mediapipe")

    assert result.accepted is False
    assert result.reason == "adapter_unavailable"


def test_pipeline_mediapipe_model_asset_missing_is_distinct_reason():
    pipeline = _build_pipeline(
        running=True,
        frames=[object()],
        mediapipe_adapter=UnavailableMediaPipeAdapter(
            "MediaPipe Tasks available but hand landmarker model asset is not configured. "
            "Set RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH."
        ),
    )
    result = pipeline.run_once(adapter_name="mediapipe")

    assert result.accepted is False
    assert result.reason == "model_asset_missing"
    assert "model asset" in result.message


def test_pipeline_seed_observations_can_run_without_camera():
    pipeline = _build_pipeline(running=False, frames=[])
    observation = DetectionObservation(
        source="seed",
        mode="point",
        zone_id=None,
        x=150,
        y=150,
        hand_raised=True,
        confidence=0.9,
    )
    result = pipeline.run_once(adapter_name="fake", observations=[observation])

    assert result.accepted is True
    assert result.frame_processed is True
    assert result.results[0].zone_hit.zone_id == "seat-a1"


def test_pipeline_seed_observations_require_fake_adapter():
    pipeline = _build_pipeline(running=True, frames=[object()])
    observation = DetectionObservation(
        source="seed",
        mode="point",
        zone_id=None,
        x=150,
        y=150,
        hand_raised=True,
        confidence=0.9,
    )
    result = pipeline.run_once(adapter_name="mediapipe", observations=[observation])

    assert result.accepted is False
    assert result.reason == "adapter_unavailable"
