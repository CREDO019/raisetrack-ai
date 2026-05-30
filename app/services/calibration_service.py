"""Calibration metadata and homography mapping service for Evre 10B/10C."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from app.models.schemas import CalibrationFile, CalibrationPoint, CoordinateSpace
from app.services.homography_service import (
    HomographyComputationResult,
    HomographyError,
    HomographyService,
)


class CalibrationError(RuntimeError):
    """Base class for calibration-related controlled errors."""


class CalibrationLoadError(CalibrationError):
    """Raised when a calibration file cannot be loaded safely."""


class CalibrationValidationError(CalibrationError):
    """Raised when calibration metadata does not satisfy required rules."""


class HomographyNotEnabled(CalibrationError):
    """Raised when homography mapping is requested but unavailable."""


MappingMethod = Literal["auto", "identity_placeholder", "homography"]


@dataclass(frozen=True)
class CalibrationMapResult:
    x: float
    y: float
    mapped_x: float
    mapped_y: float
    method: Literal["identity_placeholder", "homography"] = "identity_placeholder"
    homography_enabled: bool = False
    homography_ready: bool = False
    privacy_mode: str = "metadata_only_no_frame_storage"


class CalibrationService:
    """Loads calibration metadata and provides controlled point mapping."""

    DEFAULT_MAX_REPROJECTION_ERROR = 25.0

    def __init__(
        self,
        calibration: CalibrationFile | None = None,
        *,
        path: Path | None = None,
        load_error: str | None = None,
        homography_enabled: bool = False,
        homography_max_reprojection_error: float = DEFAULT_MAX_REPROJECTION_ERROR,
        homography_service: HomographyService | None = None,
    ) -> None:
        self._calibration = calibration
        self._path = path
        self._load_error = load_error
        self._homography_enabled = bool(homography_enabled)
        self._homography_max_reprojection_error = float(homography_max_reprojection_error)
        self._homography_service = homography_service or HomographyService()

        self._homography_result: HomographyComputationResult | None = None
        self._homography_ready: bool = False
        self._homography_warnings: list[str] = []

        if self._calibration is not None:
            self._recompute_homography_state()

    @classmethod
    def from_file(
        cls,
        path: Path,
        *,
        homography_enabled: bool = False,
        homography_max_reprojection_error: float = DEFAULT_MAX_REPROJECTION_ERROR,
    ) -> "CalibrationService":
        service = cls(
            homography_enabled=homography_enabled,
            homography_max_reprojection_error=homography_max_reprojection_error,
        )
        service.load_from_file(path)
        return service

    def load_from_file(self, path: Path) -> None:
        try:
            with path.open("r", encoding="utf-8") as calibration_file:
                raw_data = json.load(calibration_file)
        except FileNotFoundError as exc:
            raise CalibrationLoadError(f"Calibration file not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise CalibrationLoadError(f"Invalid calibration JSON: {path}") from exc

        try:
            parsed = CalibrationFile.model_validate(raw_data)
            self.validate_calibration(parsed)
        except ValidationError as exc:
            raise CalibrationLoadError(f"Calibration validation failed: {path}") from exc
        except CalibrationValidationError as exc:
            raise CalibrationLoadError(f"Calibration validation failed: {path} ({exc})") from exc

        self._calibration = parsed
        self._path = path
        self._load_error = None
        self._recompute_homography_state()

    def configure_homography(
        self,
        *,
        enabled: bool | None = None,
        max_reprojection_error: float | None = None,
        recompute: bool = True,
    ) -> None:
        if enabled is not None:
            self._homography_enabled = bool(enabled)

        if max_reprojection_error is not None:
            value = float(max_reprojection_error)
            if value <= 0:
                raise CalibrationValidationError("homography_max_reprojection_error must be > 0.")
            self._homography_max_reprojection_error = value

        if recompute:
            self._recompute_homography_state()

    def validate_calibration(self, calibration: CalibrationFile) -> None:
        if len(calibration.points) < 4:
            raise CalibrationValidationError("At least four calibration points are required.")

        seen_ids: set[str] = set()
        duplicates: set[str] = set()
        for point in calibration.points:
            if point.id in seen_ids:
                duplicates.add(point.id)
            seen_ids.add(point.id)
            self._validate_non_negative_pair(point.image, "image")
            self._validate_non_negative_pair(point.target, "target")

        if duplicates:
            duplicate_text = ", ".join(sorted(duplicates))
            raise CalibrationValidationError(f"Duplicate point id value(s): {duplicate_text}")

    def list_points(self) -> list[CalibrationPoint]:
        if self._calibration is None:
            return []
        return list(self._calibration.points)

    def get_point(self, point_id: str) -> CalibrationPoint | None:
        if self._calibration is None:
            return None
        for point in self._calibration.points:
            if point.id == point_id:
                return point
        return None

    def summarize(self) -> dict[str, Any]:
        if self._calibration is None:
            message = "Kalibrasyon yüklenmedi; metadata katmanı hazır."
            if self._load_error:
                message = f"Kalibrasyon yüklenemedi: {self._load_error}"
            return {
                "loaded": False,
                "calibration_id": None,
                "point_count": 0,
                "homography_enabled": self._homography_enabled,
                "homography_ready": False,
                "homography_method": None,
                "reprojection_error_mean": None,
                "reprojection_error_max": None,
                "warnings": list(self._homography_warnings),
                "privacy_mode": "metadata_only_no_frame_storage",
                "message": message,
                "load_error": self._load_error,
            }

        message = (
            "Kalibrasyon metadata hazır; homografi eşleme aktif."
            if self._homography_enabled and self._homography_ready
            else "Kalibrasyon metadata hazır; homografi bu evrede kontrol altında."
        )

        return {
            "loaded": True,
            "calibration_id": self._calibration.calibration_id,
            "point_count": len(self._calibration.points),
            "homography_enabled": self._homography_enabled,
            "homography_ready": self._homography_ready,
            "homography_method": self._homography_result.method if self._homography_result else None,
            "reprojection_error_mean": (
                self._homography_result.reprojection_error_mean if self._homography_result else None
            ),
            "reprojection_error_max": (
                self._homography_result.reprojection_error_max if self._homography_result else None
            ),
            "warnings": list(self._homography_warnings),
            "privacy_mode": self._calibration.privacy_mode,
            "message": message,
            "load_error": None,
        }

    def homography_metadata(self) -> dict[str, Any]:
        point_count = len(self._calibration.points) if self._calibration is not None else 0
        return {
            "enabled": self._homography_enabled,
            "ready": self._homography_ready,
            "method": self._homography_result.method if self._homography_result else None,
            "matrix": self._homography_result.matrix if self._homography_result else None,
            "point_count": point_count,
            "reprojection_error_mean": (
                self._homography_result.reprojection_error_mean if self._homography_result else None
            ),
            "reprojection_error_max": (
                self._homography_result.reprojection_error_max if self._homography_result else None
            ),
            "warnings": list(self._homography_warnings),
            "privacy_mode": "metadata_only_no_frame_storage",
        }

    def identity_mapping_supported(self) -> bool:
        return True

    def map_point(self, x: float, y: float, method: MappingMethod = "auto") -> CalibrationMapResult:
        parsed_x = float(x)
        parsed_y = float(y)
        if parsed_x < 0 or parsed_y < 0:
            raise CalibrationValidationError("Point coordinates must be non-negative.")

        normalized_method = str(method)
        if normalized_method not in {"auto", "identity_placeholder", "homography"}:
            raise CalibrationValidationError("Unsupported mapping method.")

        should_use_homography = (
            normalized_method in {"auto", "homography"}
            and self._homography_enabled
            and self._homography_ready
            and self._homography_result is not None
            and self._homography_result.matrix is not None
        )

        if should_use_homography:
            mapped_x, mapped_y = self._homography_service.apply(
                self._homography_result.matrix,
                parsed_x,
                parsed_y,
            )
            return CalibrationMapResult(
                x=parsed_x,
                y=parsed_y,
                mapped_x=mapped_x,
                mapped_y=mapped_y,
                method="homography",
                homography_enabled=self._homography_enabled,
                homography_ready=self._homography_ready,
            )

        return CalibrationMapResult(
            x=parsed_x,
            y=parsed_y,
            mapped_x=parsed_x,
            mapped_y=parsed_y,
            method="identity_placeholder",
            homography_enabled=self._homography_enabled,
            homography_ready=self._homography_ready,
        )

    def map_point_auto(self, x: float, y: float) -> CalibrationMapResult:
        return self.map_point(x=x, y=y, method="auto")

    def map_point_identity(self, x: float, y: float) -> CalibrationMapResult:
        return self.map_point(x=x, y=y, method="identity_placeholder")

    def map_point_homography(self, x: float, y: float) -> CalibrationMapResult:
        if not self._homography_enabled or not self._homography_ready:
            raise HomographyNotEnabled("Homography mapping is not ready in the current configuration.")
        return self.map_point(x=x, y=y, method="homography")

    def is_homography_ready(self) -> bool:
        return bool(
            self._homography_enabled
            and self._homography_ready
            and self._homography_result is not None
            and self._homography_result.matrix is not None
        )

    def target_space_matches_zone_space(self, zone_coordinate_space: CoordinateSpace) -> bool:
        if self._calibration is None:
            return False
        return (
            int(self._calibration.target_space.width) == int(zone_coordinate_space.width)
            and int(self._calibration.target_space.height) == int(zone_coordinate_space.height)
        )

    def mapping_summary(self) -> dict[str, Any]:
        summary = self.summarize()
        if self._calibration is None:
            return {
                "loaded": False,
                "homography_enabled": bool(summary.get("homography_enabled", False)),
                "homography_ready": bool(summary.get("homography_ready", False)),
                "homography_method": summary.get("homography_method"),
                "coordinate_space": None,
                "target_space": None,
                "warnings": list(summary.get("warnings", [])),
                "privacy_mode": "metadata_only_no_frame_storage",
            }

        coordinate_space = {
            "type": self._calibration.coordinate_space.type,
            "width": int(self._calibration.coordinate_space.width),
            "height": int(self._calibration.coordinate_space.height),
        }
        target_space = {
            "type": self._calibration.target_space.type,
            "width": int(self._calibration.target_space.width),
            "height": int(self._calibration.target_space.height),
            "unit": self._calibration.target_space.unit,
        }
        return {
            "loaded": True,
            "homography_enabled": bool(summary.get("homography_enabled", False)),
            "homography_ready": bool(summary.get("homography_ready", False)),
            "homography_method": summary.get("homography_method"),
            "coordinate_space": coordinate_space,
            "target_space": target_space,
            "warnings": list(summary.get("warnings", [])),
            "privacy_mode": self._calibration.privacy_mode,
        }

    def set_load_error(self, message: str) -> None:
        self._calibration = None
        self._load_error = message
        self._homography_result = None
        self._homography_ready = False
        self._homography_warnings = []

    def _recompute_homography_state(self) -> None:
        self._homography_result = None
        self._homography_ready = False
        self._homography_warnings = []

        if not self._homography_enabled:
            return
        if self._calibration is None:
            self._homography_warnings.append("calibration_not_loaded")
            return

        try:
            result = self._homography_service.compute_from_points(self._calibration.points)
        except HomographyError as exc:
            self._homography_warnings.append(str(exc))
            return

        self._homography_result = result
        self._homography_warnings.extend(result.warnings)

        reproj_max = result.reprojection_error_max
        if reproj_max is None:
            self._homography_warnings.append("reprojection_error_unavailable")
            self._homography_ready = False
            return

        if reproj_max > self._homography_max_reprojection_error:
            self._homography_warnings.append(
                f"reprojection_error_max_above_threshold: {reproj_max:.6f} > {self._homography_max_reprojection_error:.6f}"
            )
            self._homography_ready = False
            return

        self._homography_ready = result.matrix is not None

    @staticmethod
    def _validate_non_negative_pair(value: tuple[float, float], name: str) -> None:
        if len(value) != 2:
            raise CalibrationValidationError(f"{name} must contain exactly two numeric values.")
        if value[0] < 0 or value[1] < 0:
            raise CalibrationValidationError(f"{name} coordinates must be non-negative.")
