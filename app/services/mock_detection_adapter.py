"""Fake detection adapter used for interface and integration tests."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Any, Iterable

from app.services.detection_adapter import DetectionObservation


class FakeDetectionAdapter:
    name = "fake-detection-adapter"
    version = "0.1.0"

    def __init__(self, seed_observations: Iterable[DetectionObservation] | None = None) -> None:
        self._seed_observations = list(seed_observations or [])

    def set_seed_observations(self, observations: Iterable[DetectionObservation]) -> None:
        self._seed_observations = list(observations)

    def process_frame(
        self,
        frame: Any,
        observed_at: datetime | None = None,
    ) -> list[DetectionObservation]:
        # Intentionally ignores frame content; returns deterministic metadata-only observations.
        _ = frame
        if observed_at is None:
            return list(self._seed_observations)
        return [replace(observation, observed_at=observed_at) for observation in self._seed_observations]

    def get_status(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "seed_count": len(self._seed_observations),
            "privacy_mode": "metadata_only_no_frame_storage",
        }
