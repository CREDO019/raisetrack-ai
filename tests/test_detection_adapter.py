from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.schemas import DetectionObservationModel
from app.services.detection_adapter import DetectionObservation
from app.services.mock_detection_adapter import FakeDetectionAdapter


def test_fake_adapter_returns_seed_observations():
    seed = [
        DetectionObservation(
            source="fake",
            mode="zone_id",
            zone_id="seat-a1",
            x=None,
            y=None,
            hand_raised=True,
            confidence=0.95,
            observed_at=datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc),
            metadata={"scenario": "seed"},
        )
    ]
    adapter = FakeDetectionAdapter(seed_observations=seed)

    output = adapter.process_frame(frame={"ignored": True})

    assert len(output) == 1
    assert output[0].zone_id == "seat-a1"
    assert output[0].mode == "zone_id"
    assert output[0].metadata["scenario"] == "seed"


def test_adapter_output_does_not_contain_raw_frame_fields():
    adapter = FakeDetectionAdapter(
        seed_observations=[
            DetectionObservation(
                source="fake",
                mode="zone_id",
                zone_id="seat-a1",
                x=None,
                y=None,
                hand_raised=True,
                confidence=0.91,
                metadata={"note": "metadata-only"},
            )
        ]
    )

    output = adapter.process_frame(frame={"frame": "raw-bytes-not-used"})

    assert len(output) == 1
    assert not hasattr(output[0], "frame")
    serialized = str(output[0])
    assert "base64" not in serialized
    assert "video" not in serialized
    assert "image" not in serialized


def test_detection_observation_schema_zone_id_mode_valid():
    model = DetectionObservationModel(
        source="adapter",
        mode="zone_id",
        zone_id="seat-a1",
        hand_raised=True,
        confidence=0.75,
    )
    assert model.zone_id == "seat-a1"
    assert model.x is None and model.y is None


def test_detection_observation_schema_point_mode_valid():
    model = DetectionObservationModel(
        source="adapter",
        mode="point",
        x=150,
        y=200,
        hand_raised=False,
        confidence=0.55,
    )
    assert model.zone_id is None
    assert model.x == 150
    assert model.y == 200


def test_detection_observation_confidence_range_validation():
    with pytest.raises(ValidationError):
        DetectionObservationModel(
            source="adapter",
            mode="zone_id",
            zone_id="seat-a1",
            hand_raised=True,
            confidence=1.1,
        )


def test_detection_observation_requires_hand_raised():
    with pytest.raises(ValidationError):
        DetectionObservationModel(
            source="adapter",
            mode="zone_id",
            zone_id="seat-a1",
            confidence=0.5,
        )


def test_detection_observation_observed_at_is_optional():
    model = DetectionObservationModel(
        source="adapter",
        mode="zone_id",
        zone_id="seat-a1",
        hand_raised=True,
        confidence=0.5,
        observed_at=None,
    )
    assert model.observed_at is None
