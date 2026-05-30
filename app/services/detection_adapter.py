"""Detection adapter interface for phase-5A integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, Protocol


DetectionMode = Literal["zone_id", "point"]


@dataclass(frozen=True)
class DetectionObservation:
    source: str
    mode: DetectionMode
    zone_id: str | None
    x: float | None
    y: float | None
    hand_raised: bool
    confidence: float
    observed_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.source.strip():
            raise ValueError("source must be a non-empty string.")
        if not 0.0 <= float(self.confidence) <= 1.0:
            raise ValueError("confidence must be between 0 and 1.")
        if self.mode == "zone_id" and not self.zone_id:
            raise ValueError("zone_id mode requires zone_id.")
        if self.mode == "point" and (self.x is None or self.y is None):
            raise ValueError("point mode requires x and y.")
        if self.x is not None and self.x < 0:
            raise ValueError("x must be non-negative.")
        if self.y is not None and self.y < 0:
            raise ValueError("y must be non-negative.")


class DetectionAdapter(Protocol):
    """Common adapter contract for future MediaPipe/YOLO integrations."""

    name: str
    version: str

    def process_frame(
        self,
        frame: Any,
        observed_at: datetime | None = None,
    ) -> list[DetectionObservation]:
        """Produces metadata-only observations. Must not persist or return raw frames."""

    def get_status(self) -> dict[str, Any]:
        """Returns adapter runtime metadata without image/frame payloads."""
