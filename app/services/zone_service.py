"""Zone loading, validation, and point hit-testing service."""

from __future__ import annotations

import json
from pathlib import Path
from dataclasses import dataclass

from pydantic import ValidationError

from app.models.schemas import CoordinateSpace, Point2D, ZoneDefinition, ZoneFile


ZONE_PRIORITY = {
    "seat": 1,
    "row": 2,
    "block": 3,
    "aisle": 4,
    "ignore": 5,
}


class ZoneLoadError(RuntimeError):
    """Raised when zone configuration cannot be loaded or validated."""


@dataclass(frozen=True)
class ZoneMatchResult:
    zone: ZoneDefinition | None
    multiple_matches: bool
    matched_zone_ids: list[str]


class ZoneService:
    def __init__(self, zones_file: ZoneFile | None = None, path: Path | None = None) -> None:
        self._zones_file = zones_file
        self._zones_by_id = self._index_zones(zones_file.zones if zones_file else [])
        self._path = path

    @classmethod
    def from_file(cls, path: Path) -> "ZoneService":
        service = cls()
        service.load_zones(path)
        return service

    def load_zones(self, path: Path) -> None:
        try:
            with path.open("r", encoding="utf-8") as zone_file:
                raw_data = json.load(zone_file)
        except FileNotFoundError as exc:
            raise ZoneLoadError(f"Zone file not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise ZoneLoadError(f"Invalid zone JSON: {path}") from exc

        try:
            parsed = ZoneFile.model_validate(raw_data)
            self.validate_zone_file(parsed)
        except ValidationError as exc:
            raise ZoneLoadError(f"Zone file validation failed: {path}") from exc
        except ValueError as exc:
            raise ZoneLoadError(f"Zone file validation failed: {path} ({exc})") from exc

        self._zones_file = parsed
        self._zones_by_id = self._index_zones(parsed.zones)
        self._path = path

    def reload(self) -> None:
        if self._path is None:
            raise ZoneLoadError("Zone file path is not set; cannot reload.")
        self.load_zones(self._path)

    def list_zones(self, include_ignore: bool = True) -> list[ZoneDefinition]:
        zones = self._require_zones_file().zones
        if include_ignore:
            return list(zones)
        return [zone for zone in zones if zone.zone_type != "ignore"]

    def get_zone(self, zone_id: str) -> ZoneDefinition | None:
        return self._zones_by_id.get(zone_id)

    def point_in_zone(
        self,
        x: float,
        y: float,
        include_ignore_zones: bool = False,
    ) -> ZoneMatchResult:
        point = Point2D(x=float(x), y=float(y))
        candidates: list[tuple[int, int, ZoneDefinition]] = []

        for index, zone in enumerate(self._require_zones_file().zones):
            if not include_ignore_zones and zone.zone_type == "ignore":
                continue
            if _point_in_polygon((point.x, point.y), zone.polygon):
                priority = ZONE_PRIORITY.get(zone.zone_type, 999)
                candidates.append((priority, index, zone))

        if not candidates:
            return ZoneMatchResult(zone=None, multiple_matches=False, matched_zone_ids=[])

        candidates.sort(key=lambda item: (item[0], item[1]))
        selected_zone = candidates[0][2]
        matched_zone_ids = [candidate[2].zone_id for candidate in candidates]
        return ZoneMatchResult(
            zone=selected_zone,
            multiple_matches=len(candidates) > 1,
            matched_zone_ids=matched_zone_ids,
        )

    def validate_zone_file(self, zone_file: ZoneFile | None = None) -> None:
        parsed = zone_file or self._require_zones_file()
        seen_ids: set[str] = set()
        for zone in parsed.zones:
            if zone.zone_id in seen_ids:
                raise ValueError(f"Duplicate zone_id: {zone.zone_id}")
            seen_ids.add(zone.zone_id)
            self.validate_polygon(zone.polygon)

    def validate_polygon(self, polygon: list[tuple[float, float]]) -> None:
        _validate_polygon(polygon)

    @property
    def zone_file(self) -> ZoneFile:
        return self._require_zones_file()

    @property
    def venue_id(self) -> str:
        return self._require_zones_file().venue_id

    @property
    def venue_name(self) -> str:
        return self._require_zones_file().venue_name

    @property
    def camera_id(self) -> str:
        return self._require_zones_file().camera_id

    @property
    def coordinate_space(self) -> CoordinateSpace:
        return self._require_zones_file().coordinate_space

    def _require_zones_file(self) -> ZoneFile:
        if self._zones_file is None:
            raise ZoneLoadError("Zones have not been loaded.")
        return self._zones_file

    def _index_zones(self, zones: list[ZoneDefinition]) -> dict[str, ZoneDefinition]:
        return {zone.zone_id: zone for zone in zones}


def _validate_polygon(polygon: list[tuple[float, float]]) -> None:
    if len(polygon) < 3:
        raise ValueError("Polygon must have at least three points.")

    area = 0.0
    for index, (x1, y1) in enumerate(polygon):
        x2, y2 = polygon[(index + 1) % len(polygon)]
        area += (x1 * y2) - (x2 * y1)

    if abs(area) < 1e-12:
        raise ValueError("Polygon area must be greater than zero.")


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    _validate_polygon(polygon)
    x, y = point

    for start, end in _polygon_edges(polygon):
        if _point_on_segment(point, start, end):
            return True

    inside = False
    j = len(polygon) - 1
    for i, current in enumerate(polygon):
        current_x, current_y = current
        previous_x, previous_y = polygon[j]
        intersects = (current_y > y) != (previous_y > y)
        if intersects:
            slope_x = (previous_x - current_x) * (y - current_y) / (
                previous_y - current_y
            ) + current_x
            if x < slope_x:
                inside = not inside
        j = i
    return inside


def _polygon_edges(
    polygon: list[tuple[float, float]]
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    return [(polygon[index], polygon[(index + 1) % len(polygon)]) for index in range(len(polygon))]


def _point_on_segment(
    point: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
    epsilon: float = 1e-9,
) -> bool:
    px, py = point
    sx, sy = start
    ex, ey = end

    cross = (px - sx) * (ey - sy) - (py - sy) * (ex - sx)
    if abs(cross) > epsilon:
        return False

    min_x, max_x = sorted((sx, ex))
    min_y, max_y = sorted((sy, ey))
    return min_x - epsilon <= px <= max_x + epsilon and min_y - epsilon <= py <= max_y + epsilon
