from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np
import pytest

import app.services.mediapipe_hand_adapter as mediapipe_module
from app.services.mediapipe_hand_adapter import HandCandidate, MediaPipeHandAdapter


FORBIDDEN_FIELDS = {"frame", "image", "video", "base64"}


class FakeImageFormat:
    SRGB = "SRGB"


class FakeImage:
    def __init__(self, *, image_format, data):
        self.image_format = image_format
        self.data = data


class FakeMediaPipeWithoutSolutions:
    Image = FakeImage
    ImageFormat = FakeImageFormat


class FakeBaseOptions:
    def __init__(self, *, model_asset_path):
        self.model_asset_path = model_asset_path


class FakeLandmarkerOptions:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeTasksLandmarker:
    @classmethod
    def create_from_options(cls, options):
        _ = options
        return cls()

    def detect(self, image):
        _ = image
        landmarks = [
            SimpleNamespace(x=0.25, y=0.20),
            SimpleNamespace(x=0.75, y=0.30),
        ]
        handedness = [SimpleNamespace(score=0.91, category_name="Right")]
        return SimpleNamespace(hand_landmarks=[landmarks], handedness=[handedness])

    def close(self):
        return None


def _fake_tasks_api():
    return {
        "base_options_cls": FakeBaseOptions,
        "landmarker_cls": FakeTasksLandmarker,
        "options_cls": FakeLandmarkerOptions,
    }


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_FIELDS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def _assert_bbox_metadata(metadata, *, frame_width: int, frame_height: int) -> None:
    bbox = metadata["bbox"]
    assert set(bbox) == {"x", "y", "width", "height", "x_min", "y_min", "x_max", "y_max"}
    assert 0 <= bbox["x_min"] <= frame_width
    assert 0 <= bbox["x_max"] <= frame_width
    assert 0 <= bbox["y_min"] <= frame_height
    assert 0 <= bbox["y_max"] <= frame_height
    assert bbox["width"] > 0
    assert bbox["height"] > 0
    assert bbox["x"] == bbox["x_min"]
    assert bbox["y"] == bbox["y_min"]
    assert metadata["hand_center"]["x"] >= 0
    assert metadata["hand_center"]["y"] >= 0
    assert metadata["landmark_count"] > 0
    assert 0.0 <= metadata["confidence"] <= 1.0
    assert metadata["reason"] == "hand_detected"


def test_mediapipe_adapter_import_is_safe_and_reports_status():
    adapter = MediaPipeHandAdapter()
    status = adapter.get_status()

    assert status["name"] == "mediapipe-hand-adapter"
    assert status["version"] == "0.2.0"
    assert isinstance(status["available"], bool)
    assert status["api"] in {"none", "legacy_solutions", "tasks"}
    assert "privacy_mode" in status
    if not status["available"]:
        assert status["message"]
        assert "module 'mediapipe' has no attribute 'solutions'" not in status["message"]


def test_mediapipe_adapter_none_frame_returns_empty_list():
    adapter = MediaPipeHandAdapter()
    assert adapter.process_frame(frame=None) == []


def test_mediapipe_without_solutions_uses_tasks_status_without_crashing(monkeypatch):
    monkeypatch.setattr(mediapipe_module, "mp", FakeMediaPipeWithoutSolutions())
    monkeypatch.delenv("RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH", raising=False)
    monkeypatch.setattr(
        mediapipe_module,
        "_load_tasks_api",
        lambda: (_fake_tasks_api(), ""),
    )

    adapter = MediaPipeHandAdapter()
    status = adapter.get_status()

    assert status["available"] is False
    assert status["api"] == "tasks"
    assert "model asset is not configured" in status["message"]
    assert "has no attribute 'solutions'" not in status["message"]


def test_runtime_status_reports_tasks_model_path_missing(monkeypatch):
    monkeypatch.setattr(mediapipe_module, "mp", FakeMediaPipeWithoutSolutions())
    monkeypatch.delenv("RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH", raising=False)
    monkeypatch.setattr(
        mediapipe_module,
        "_load_tasks_api",
        lambda: (_fake_tasks_api(), ""),
    )

    status = MediaPipeHandAdapter.runtime_status()

    assert status["available"] is False
    assert status["api"] == "tasks"
    assert "RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH" in status["message"]


def test_legacy_solutions_mock_produces_point_observation(monkeypatch):
    class FakeLegacyHandsRuntime:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def process(self, frame):
            _ = frame
            landmarks = [
                SimpleNamespace(x=0.10, y=0.10),
                SimpleNamespace(x=0.20, y=0.20),
            ]
            hand_landmarks = SimpleNamespace(landmark=landmarks)
            handedness = SimpleNamespace(
                classification=[SimpleNamespace(score=0.87, label="Left")]
            )
            return SimpleNamespace(
                multi_hand_landmarks=[hand_landmarks],
                multi_handedness=[handedness],
            )

        def close(self):
            return None

    fake_mp = SimpleNamespace(
        solutions=SimpleNamespace(hands=SimpleNamespace(Hands=FakeLegacyHandsRuntime))
    )
    monkeypatch.setattr(mediapipe_module, "mp", fake_mp)

    adapter = MediaPipeHandAdapter()
    status = adapter.get_status()
    observations = adapter.process_frame(np.zeros((100, 200, 3), dtype=np.uint8))

    assert status["available"] is True
    assert status["api"] == "legacy_solutions"
    assert len(observations) == 1
    assert observations[0].source == "mediapipe"
    assert observations[0].mode == "point"
    assert observations[0].metadata["adapter_api"] == "legacy_solutions"
    assert observations[0].metadata["landmark_count"] == 2
    _assert_bbox_metadata(observations[0].metadata, frame_width=200, frame_height=100)
    assert observations[0].metadata["handedness"] == "left"
    _assert_no_forbidden_keys(observations[0].__dict__)


def test_tasks_mock_produces_point_observation(monkeypatch, tmp_path):
    model_path = tmp_path / "hand_landmarker.task"
    model_path.write_bytes(b"test-model-placeholder")
    monkeypatch.setattr(mediapipe_module, "mp", FakeMediaPipeWithoutSolutions())
    monkeypatch.setattr(
        mediapipe_module,
        "_load_tasks_api",
        lambda: (_fake_tasks_api(), ""),
    )

    adapter = MediaPipeHandAdapter(model_asset_path=str(model_path))
    observations = adapter.process_frame(
        np.zeros((100, 200, 3), dtype=np.uint8),
        observed_at=datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc),
    )

    status = adapter.get_status()
    assert status["available"] is True
    assert status["api"] == "tasks"
    assert len(observations) == 1
    observation = observations[0]
    assert observation.source == "mediapipe"
    assert observation.mode == "point"
    assert observation.zone_id is None
    assert observation.x is not None and observation.x >= 0
    assert observation.y is not None and observation.y >= 0
    assert observation.hand_raised is True
    assert 0.0 <= observation.confidence <= 1.0
    assert observation.metadata["adapter_api"] == "tasks"
    assert observation.metadata["adapter_version"] == "0.2.0"
    assert observation.metadata["model_asset_path_set"] is True
    assert observation.metadata["frame_width"] == 200
    assert observation.metadata["frame_height"] == 100
    assert observation.metadata["reason"] == "hand_detected"
    assert observation.metadata["handedness"] == "right"
    _assert_bbox_metadata(observation.metadata, frame_width=200, frame_height=100)
    _assert_no_forbidden_keys(observation.__dict__)


def test_mediapipe_adapter_mocked_candidates_produce_point_observations(monkeypatch):
    adapter = MediaPipeHandAdapter()
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    observed_at = datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc)

    monkeypatch.setattr(adapter, "_available", True)
    monkeypatch.setattr(adapter, "_hands", object())
    monkeypatch.setattr(adapter, "_api", "legacy_solutions")

    def fake_extract(*, frame, width, height):
        assert width == 1280
        assert height == 720
        _ = frame
        return [
            HandCandidate(x_px=100, y_px=120, score=0.92, handedness="left", landmark_count=21),
            HandCandidate(x_px=200, y_px=600, score=0.81, handedness="right", landmark_count=21),
        ]

    monkeypatch.setattr(adapter, "_extract_hand_candidates", fake_extract)
    observations = adapter.process_frame(frame=frame, observed_at=observed_at)

    assert len(observations) == 2
    for observation in observations:
        assert observation.source == "mediapipe"
        assert observation.mode == "point"
        assert observation.zone_id is None
        assert observation.x is not None and observation.x >= 0
        assert observation.y is not None and observation.y >= 0
        assert 0.0 <= observation.confidence <= 1.0
        assert isinstance(observation.hand_raised, bool)
        assert observation.observed_at == observed_at
        assert observation.metadata["adapter_api"] == "legacy_solutions"
        _assert_bbox_metadata(observation.metadata, frame_width=1280, frame_height=720)
        assert observation.metadata["model_asset_path_set"] is False
        assert observation.metadata["pixel_center_x"] in {100, 200}
        assert observation.metadata["frame_width"] == 1280
        assert observation.metadata["frame_height"] == 720
        assert observation.metadata["reason"] == "hand_detected"
        assert observation.metadata["landmark_count"] == 21
        _assert_no_forbidden_keys(observation.__dict__)

    assert observations[0].hand_raised is True
    assert observations[1].hand_raised is False


def test_mediapipe_adapter_synthetic_frame_smoke():
    adapter = MediaPipeHandAdapter()
    if not adapter.get_status()["available"]:
        pytest.skip("MediaPipe is not available in this environment.")

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    observations = adapter.process_frame(
        frame=frame,
        observed_at=datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc),
    )
    assert isinstance(observations, list)
    for observation in observations:
        assert observation.mode == "point"
        assert observation.zone_id is None
        assert 0.0 <= observation.confidence <= 1.0
