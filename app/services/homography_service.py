"""Homography matrix computation and point mapping for Evre 10B/10C."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import Sequence

from app.models.schemas import CalibrationPoint

try:
    import numpy as np
except Exception:  # pragma: no cover - controlled runtime fallback
    np = None

try:
    import cv2
except Exception:  # pragma: no cover - controlled runtime fallback
    cv2 = None


class HomographyError(RuntimeError):
    """Base class for homography-related controlled errors."""


class HomographyUnavailableError(HomographyError):
    """Raised when required numeric runtime is unavailable."""


class HomographyValidationError(HomographyError):
    """Raised when homography input or matrix validation fails."""


class HomographyDegenerateError(HomographyError):
    """Raised when points are degenerate for matrix computation."""


@dataclass(frozen=True)
class HomographyComputationResult:
    enabled: bool
    method: str
    matrix: list[list[float]] | None
    point_count: int
    reprojection_error_mean: float | None
    reprojection_error_max: float | None
    warnings: list[str] = field(default_factory=list)
    privacy_mode: str = "metadata_only_no_frame_storage"


class HomographyService:
    """Computes homography matrices and applies numeric point mapping."""

    DETERMINANT_WARNING_THRESHOLD = 1e-12

    @classmethod
    def is_available(cls) -> bool:
        return np is not None

    def compute_from_points(self, points: Sequence[CalibrationPoint]) -> HomographyComputationResult:
        if not self.is_available():
            raise HomographyUnavailableError("Homography numeric runtime unavailable (numpy missing).")

        if len(points) < 4:
            raise HomographyValidationError("At least four point pairs are required for homography.")

        src, dst = self._extract_point_arrays(points)
        point_count = len(points)

        self._validate_correspondence_points(src, dst)

        if cv2 is not None:
            matrix_np, method = self._compute_with_opencv(src, dst)
        else:
            matrix_np = self._compute_with_dlt(src, dst)
            method = "dlt_least_squares"

        matrix = [[float(value) for value in row] for row in matrix_np.tolist()]
        warnings = self.validate_matrix(matrix)
        errors = self.reprojection_errors(matrix, points)

        reproj_mean = float(np.mean(errors)) if errors else 0.0
        reproj_max = float(np.max(errors)) if errors else 0.0

        return HomographyComputationResult(
            enabled=True,
            method=method,
            matrix=matrix,
            point_count=point_count,
            reprojection_error_mean=reproj_mean,
            reprojection_error_max=reproj_max,
            warnings=warnings,
        )

    def apply(self, matrix: list[list[float]], x: float, y: float) -> tuple[float, float]:
        self.validate_matrix(matrix)
        if np is None:
            raise HomographyUnavailableError("Homography numeric runtime unavailable (numpy missing).")

        h = np.array(matrix, dtype=np.float64)
        px = float(x)
        py = float(y)

        denom = (h[2, 0] * px) + (h[2, 1] * py) + h[2, 2]
        if abs(denom) < 1e-12:
            raise HomographyValidationError("Homography denominator is near zero for this point.")

        mapped_x = ((h[0, 0] * px) + (h[0, 1] * py) + h[0, 2]) / denom
        mapped_y = ((h[1, 0] * px) + (h[1, 1] * py) + h[1, 2]) / denom
        return float(mapped_x), float(mapped_y)

    def reprojection_errors(
        self,
        matrix: list[list[float]],
        points: Sequence[CalibrationPoint],
    ) -> list[float]:
        errors: list[float] = []
        for point in points:
            mapped_x, mapped_y = self.apply(matrix, point.image[0], point.image[1])
            dx = mapped_x - float(point.target[0])
            dy = mapped_y - float(point.target[1])
            errors.append(float((dx**2 + dy**2) ** 0.5))
        return errors

    def validate_matrix(self, matrix: list[list[float]] | None) -> list[str]:
        if matrix is None:
            raise HomographyValidationError("Homography matrix is missing.")
        if np is None:
            raise HomographyUnavailableError("Homography numeric runtime unavailable (numpy missing).")

        if not isinstance(matrix, list) or len(matrix) != 3:
            raise HomographyValidationError("Homography matrix must be 3x3.")
        for row in matrix:
            if not isinstance(row, list) or len(row) != 3:
                raise HomographyValidationError("Homography matrix must be 3x3.")

        try:
            h = np.array(matrix, dtype=np.float64)
        except Exception as exc:  # pragma: no cover - controlled fallback
            raise HomographyValidationError("Homography matrix values must be numeric.") from exc

        if not np.isfinite(h).all():
            raise HomographyValidationError("Homography matrix contains non-finite values.")

        warnings: list[str] = []
        determinant = float(np.linalg.det(h))
        if abs(determinant) < self.DETERMINANT_WARNING_THRESHOLD:
            warnings.append("determinant_near_zero")

        return warnings

    def _compute_with_opencv(self, src, dst):
        assert cv2 is not None  # nosec B101
        matrix, _mask = cv2.findHomography(src, dst, method=0)
        if matrix is None:
            raise HomographyDegenerateError("OpenCV homography computation returned no matrix.")

        h = np.array(matrix, dtype=np.float64)
        if not np.isfinite(h).all():
            raise HomographyValidationError("OpenCV homography matrix contains non-finite values.")
        return h, "cv2.findHomography"

    def _compute_with_dlt(self, src, dst):
        assert np is not None  # nosec B101
        a_rows: list[list[float]] = []
        b_values: list[float] = []

        for (x, y), (u, v) in zip(src.tolist(), dst.tolist()):
            a_rows.append([x, y, 1.0, 0.0, 0.0, 0.0, -x * u, -y * u])
            b_values.append(u)
            a_rows.append([0.0, 0.0, 0.0, x, y, 1.0, -x * v, -y * v])
            b_values.append(v)

        a = np.array(a_rows, dtype=np.float64)
        b = np.array(b_values, dtype=np.float64)

        rank = np.linalg.matrix_rank(a)
        if rank < 8:
            raise HomographyDegenerateError(
                f"Point configuration is degenerate for homography (rank={rank})."
            )

        solution, _residuals, _rank, _svals = np.linalg.lstsq(a, b, rcond=None)
        h11, h12, h13, h21, h22, h23, h31, h32 = solution.tolist()
        h = np.array(
            [
                [h11, h12, h13],
                [h21, h22, h23],
                [h31, h32, 1.0],
            ],
            dtype=np.float64,
        )
        if not np.isfinite(h).all():
            raise HomographyValidationError("DLT homography matrix contains non-finite values.")
        return h

    def _extract_point_arrays(self, points: Sequence[CalibrationPoint]):
        assert np is not None  # nosec B101
        src = np.array([[float(point.image[0]), float(point.image[1])] for point in points], dtype=np.float64)
        dst = np.array([[float(point.target[0]), float(point.target[1])] for point in points], dtype=np.float64)
        return src, dst

    def _validate_correspondence_points(self, src, dst) -> None:
        assert np is not None  # nosec B101

        if len(src) < 4 or len(dst) < 4:
            raise HomographyValidationError("At least four point pairs are required for homography.")

        src_pairs = {(float(x), float(y)) for x, y in src.tolist()}
        dst_pairs = {(float(x), float(y)) for x, y in dst.tolist()}
        if len(src_pairs) != len(src):
            raise HomographyValidationError("Duplicate image points detected.")
        if len(dst_pairs) != len(dst):
            raise HomographyValidationError("Duplicate target points detected.")

        if not self._has_non_collinear_points(src):
            raise HomographyDegenerateError("Image points are collinear or near-collinear.")
        if not self._has_non_collinear_points(dst):
            raise HomographyDegenerateError("Target points are collinear or near-collinear.")

    @staticmethod
    def _has_non_collinear_points(points, epsilon: float = 1e-8) -> bool:
        for i, j, k in combinations(range(len(points)), 3):
            ax, ay = points[i]
            bx, by = points[j]
            cx, cy = points[k]
            area2 = abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax))
            if area2 > epsilon:
                return True
        return False
