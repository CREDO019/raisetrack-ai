"""Coordinate mapping helpers for frame-to-zone alignment."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CoordinateMappingResult:
    original_x: float
    original_y: float
    mapped_x: float
    mapped_y: float
    source_width: float | None
    source_height: float | None
    target_width: float
    target_height: float
    scale_x: float
    scale_y: float
    coordinate_mapped: bool

    def as_metadata(self) -> dict[str, float | bool | None]:
        return {
            "original_x": self.original_x,
            "original_y": self.original_y,
            "mapped_x": self.mapped_x,
            "mapped_y": self.mapped_y,
            "source_width": self.source_width,
            "source_height": self.source_height,
            "target_width": self.target_width,
            "target_height": self.target_height,
            "scale_x": self.scale_x,
            "scale_y": self.scale_y,
            "coordinate_mapped": self.coordinate_mapped,
        }


class CoordinateMapper:
    """Maps metadata-only points between image pixel coordinate spaces."""

    @staticmethod
    def validate_dimensions(width: float, height: float) -> None:
        if float(width) <= 0 or float(height) <= 0:
            raise ValueError("Coordinate dimensions must be greater than zero.")

    @classmethod
    def scale_factors(
        cls,
        source_width: float,
        source_height: float,
        target_width: float,
        target_height: float,
    ) -> tuple[float, float]:
        cls.validate_dimensions(source_width, source_height)
        cls.validate_dimensions(target_width, target_height)
        return float(target_width) / float(source_width), float(target_height) / float(source_height)

    @classmethod
    def map_point(
        cls,
        x: float,
        y: float,
        source_width: float,
        source_height: float,
        target_width: float,
        target_height: float,
        *,
        clamp: bool = False,
    ) -> CoordinateMappingResult:
        scale_x, scale_y = cls.scale_factors(
            source_width=source_width,
            source_height=source_height,
            target_width=target_width,
            target_height=target_height,
        )
        mapped_x = float(x) * scale_x
        mapped_y = float(y) * scale_y
        if clamp:
            mapped_x = _clamp(mapped_x, 0.0, float(target_width))
            mapped_y = _clamp(mapped_y, 0.0, float(target_height))

        return CoordinateMappingResult(
            original_x=float(x),
            original_y=float(y),
            mapped_x=mapped_x,
            mapped_y=mapped_y,
            source_width=float(source_width),
            source_height=float(source_height),
            target_width=float(target_width),
            target_height=float(target_height),
            scale_x=scale_x,
            scale_y=scale_y,
            coordinate_mapped=(
                float(source_width) != float(target_width)
                or float(source_height) != float(target_height)
                or mapped_x != float(x)
                or mapped_y != float(y)
            ),
        )

    @classmethod
    def maybe_map_point_if_needed(
        cls,
        x: float,
        y: float,
        source_width: float | None,
        source_height: float | None,
        target_width: float,
        target_height: float,
        *,
        clamp: bool = False,
    ) -> CoordinateMappingResult:
        cls.validate_dimensions(target_width, target_height)
        if source_width is None or source_height is None:
            return CoordinateMappingResult(
                original_x=float(x),
                original_y=float(y),
                mapped_x=float(x),
                mapped_y=float(y),
                source_width=None,
                source_height=None,
                target_width=float(target_width),
                target_height=float(target_height),
                scale_x=1.0,
                scale_y=1.0,
                coordinate_mapped=False,
            )

        return cls.map_point(
            x=x,
            y=y,
            source_width=source_width,
            source_height=source_height,
            target_width=target_width,
            target_height=target_height,
            clamp=clamp,
        )


def _clamp(value: float, lower: float, upper: float) -> float:
    return min(upper, max(lower, value))
