"""MediaPipe-backed hand observation adapter (phase-5B)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
from typing import Any

from app.services.detection_adapter import DetectionObservation


try:
    import mediapipe as mp
except Exception as exc:  # pragma: no cover - runtime/environment specific
    mp = None
    _MEDIAPIPE_IMPORT_ERROR = str(exc)
else:  # pragma: no cover - exercised when mediapipe is available in runtime
    _MEDIAPIPE_IMPORT_ERROR = ""


@dataclass(frozen=True)
class HandCandidate:
    x_px: int
    y_px: int
    score: float
    handedness: str | None
    landmark_count: int
    normalized_center_x: float | None = None
    normalized_center_y: float | None = None
    bbox: dict[str, float] | None = None


class MediaPipeHandAdapter:
    name = "mediapipe-hand-adapter"
    version = "0.2.0"

    def __init__(
        self,
        *,
        max_num_hands: int = 2,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        model_asset_path: str | None = None,
    ) -> None:
        self._available = False
        self._api = "none"
        self._hands = None
        self._landmarker = None
        self._status_message = "MediaPipe adapter is not initialized."
        self._model_asset_path = model_asset_path or os.getenv("RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH")

        if mp is None:
            self._status_message = (
                "MediaPipe is not available. "
                f"{_MEDIAPIPE_IMPORT_ERROR or 'Import failed in current environment.'}"
            )
            return

        if _has_legacy_hands_api(mp):
            legacy_error = self._initialize_legacy(
                max_num_hands=max_num_hands,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
            if self._available:
                return
        else:
            legacy_error = "MediaPipe legacy solutions Hands API is not available."

        tasks_error = self._initialize_tasks(
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        if self._available:
            return

        self._status_message = f"{legacy_error} {tasks_error}".strip()

    @classmethod
    def runtime_availability(cls) -> tuple[bool, str]:
        status = cls.runtime_status()
        return bool(status["available"]), str(status["message"])

    @classmethod
    def runtime_status(cls) -> dict[str, Any]:
        if mp is None:
            return {
                "available": False,
                "api": "none",
                "message": _MEDIAPIPE_IMPORT_ERROR or "MediaPipe import failed.",
            }

        if _has_legacy_hands_api(mp):
            return {
                "available": True,
                "api": "legacy_solutions",
                "message": "MediaPipe legacy solutions Hands API is available.",
            }

        tasks_api, tasks_error = _load_tasks_api()
        if tasks_api is None:
            return {
                "available": False,
                "api": "none",
                "message": (
                    "MediaPipe import is available, but neither legacy solutions Hands "
                    f"nor Tasks HandLandmarker API is usable. {tasks_error}"
                ),
            }

        model_path = os.getenv("RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH")
        if not model_path:
            return {
                "available": False,
                "api": "tasks",
                "message": (
                    "MediaPipe Tasks available but hand landmarker model asset is not configured. "
                    "Set RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH."
                ),
            }

        if not Path(model_path).exists():
            return {
                "available": False,
                "api": "tasks",
                "message": f"MediaPipe Tasks model asset not found: {model_path}",
            }

        return {
            "available": True,
            "api": "tasks",
            "message": "MediaPipe Tasks HandLandmarker API and model asset are available.",
        }

    def process_frame(
        self,
        frame: Any,
        observed_at: datetime | None = None,
    ) -> list[DetectionObservation]:
        if frame is None:
            return []
        if not self._available:
            return []

        height, width = _frame_dimensions(frame)
        if height <= 0 or width <= 0:
            return []

        candidates = self._extract_hand_candidates(frame=frame, width=width, height=height)
        observations: list[DetectionObservation] = []
        for candidate in candidates:
            hand_raised = candidate.y_px < (height / 2)
            confidence = _clamp_confidence(candidate.score)
            bbox = candidate.bbox or _point_bbox(
                x_px=candidate.x_px,
                y_px=candidate.y_px,
                width=width,
                height=height,
            )
            normalized_center_x = (
                candidate.normalized_center_x
                if candidate.normalized_center_x is not None
                else candidate.x_px / max(1, width - 1)
            )
            normalized_center_y = (
                candidate.normalized_center_y
                if candidate.normalized_center_y is not None
                else candidate.y_px / max(1, height - 1)
            )
            observations.append(
                DetectionObservation(
                    source="mediapipe",
                    mode="point",
                    zone_id=None,
                    x=float(candidate.x_px),
                    y=float(candidate.y_px),
                    hand_raised=hand_raised,
                    confidence=confidence,
                    observed_at=observed_at,
                    metadata={
                        "adapter_api": self._api,
                        "model_asset_path_set": bool(self._model_asset_path),
                        "bbox": bbox,
                        "landmark_count": candidate.landmark_count,
                        "hand_center": {
                            "x": float(candidate.x_px),
                            "y": float(candidate.y_px),
                        },
                        "normalized_center_x": normalized_center_x,
                        "normalized_center_y": normalized_center_y,
                        "pixel_center_x": candidate.x_px,
                        "pixel_center_y": candidate.y_px,
                        "frame_width": width,
                        "frame_height": height,
                        "hand_raised_heuristic": "center_y_in_upper_half",
                        "reason": "hand_detected",
                        "handedness": candidate.handedness,
                        "confidence": confidence,
                        "adapter_version": self.version,
                    },
                )
            )

        return observations

    def get_status(self) -> dict[str, Any]:
        available = bool(
            self._available
            and (
                (self._api == "legacy_solutions" and self._hands is not None)
                or (self._api == "tasks" and self._landmarker is not None)
            )
        )
        return {
            "name": self.name,
            "version": self.version,
            "available": available,
            "api": self._api,
            "message": self._status_message,
            "model_asset_path_set": bool(self._model_asset_path),
            "model_asset_status": _model_asset_status(self._model_asset_path),
            "privacy_mode": "metadata_only_no_frame_storage",
        }

    def close(self) -> None:
        for runtime in (self._hands, self._landmarker):
            if runtime is None:
                continue
            close_fn = getattr(runtime, "close", None)
            if callable(close_fn):  # pragma: no cover - runtime/environment specific
                close_fn()
        self._hands = None
        self._landmarker = None

    def _initialize_legacy(
        self,
        *,
        max_num_hands: int,
        min_detection_confidence: float,
        min_tracking_confidence: float,
    ) -> str:
        try:  # pragma: no cover - environment-dependent
            self._hands = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=max_num_hands,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
        except Exception as exc:
            self._hands = None
            return f"MediaPipe legacy Hands initialization failed: {exc}"

        self._available = True
        self._api = "legacy_solutions"
        self._status_message = "MediaPipe legacy solutions Hands API initialized."
        return ""

    def _initialize_tasks(
        self,
        *,
        max_num_hands: int,
        min_detection_confidence: float,
        min_tracking_confidence: float,
    ) -> str:
        tasks_api, tasks_error = _load_tasks_api()
        if tasks_api is None:
            self._api = "none"
            return tasks_error

        self._api = "tasks"
        if not self._model_asset_path:
            return (
                "MediaPipe Tasks available but hand landmarker model asset is not configured. "
                "Set RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH."
            )

        model_path = Path(self._model_asset_path)
        if not model_path.exists():
            return f"MediaPipe Tasks model asset not found: {model_path}"

        try:  # pragma: no cover - environment/model dependent
            base_options = tasks_api["base_options_cls"](model_asset_path=str(model_path))
            options = tasks_api["options_cls"](
                base_options=base_options,
                num_hands=max_num_hands,
                min_hand_detection_confidence=min_detection_confidence,
                min_hand_presence_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
            self._landmarker = tasks_api["landmarker_cls"].create_from_options(options)
        except Exception as exc:
            self._landmarker = None
            return f"MediaPipe Tasks HandLandmarker initialization failed: {exc}"

        self._available = True
        self._status_message = "MediaPipe Tasks HandLandmarker API initialized."
        return ""

    def _extract_hand_candidates(
        self,
        *,
        frame: Any,
        width: int,
        height: int,
    ) -> list[HandCandidate]:
        if self._api == "tasks":
            return self._extract_tasks_hand_candidates(frame=frame, width=width, height=height)

        if self._hands is None:
            return []

        try:  # pragma: no cover - environment/runtime specific
            rgb_frame = frame[:, :, ::-1]
            results = self._hands.process(rgb_frame)
        except Exception:
            return []

        landmarks_by_hand = getattr(results, "multi_hand_landmarks", None)
        if not landmarks_by_hand:
            return []

        handedness_by_hand = getattr(results, "multi_handedness", None) or []
        candidates: list[HandCandidate] = []
        for index, hand_landmarks in enumerate(landmarks_by_hand):
            landmarks = getattr(hand_landmarks, "landmark", None)
            if not landmarks:
                continue

            landmark_count = len(landmarks)
            center_x = sum(float(landmark.x) for landmark in landmarks) / landmark_count
            center_y = sum(float(landmark.y) for landmark in landmarks) / landmark_count
            bbox = _bbox_from_landmarks(landmarks, width=width, height=height)

            x_px = int(max(0, min(width - 1, round(center_x * (width - 1)))))
            y_px = int(max(0, min(height - 1, round(center_y * (height - 1)))))

            score = 0.75
            handedness = None
            if index < len(handedness_by_hand):
                classification = getattr(handedness_by_hand[index], "classification", None)
                if classification:
                    top = classification[0]
                    score = float(getattr(top, "score", score))
                    handedness = str(getattr(top, "label", "") or "").lower() or None

            candidates.append(
                HandCandidate(
                    x_px=x_px,
                    y_px=y_px,
                    score=score,
                    handedness=handedness,
                    landmark_count=landmark_count,
                    normalized_center_x=center_x,
                    normalized_center_y=center_y,
                    bbox=bbox,
                )
            )

        return candidates

    def _extract_tasks_hand_candidates(
        self,
        *,
        frame: Any,
        width: int,
        height: int,
    ) -> list[HandCandidate]:
        if self._landmarker is None or mp is None:
            return []

        try:  # pragma: no cover - environment/runtime specific
            rgb_frame = frame[:, :, ::-1]
            copy_fn = getattr(rgb_frame, "copy", None)
            if callable(copy_fn):
                rgb_frame = copy_fn()
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            results = self._landmarker.detect(mp_image)
        except Exception:
            return []

        landmarks_by_hand = getattr(results, "hand_landmarks", None)
        if not landmarks_by_hand:
            return []

        handedness_by_hand = getattr(results, "handedness", None) or []
        candidates: list[HandCandidate] = []
        for index, landmarks in enumerate(landmarks_by_hand):
            if not landmarks:
                continue
            landmark_count = len(landmarks)
            center_x = sum(float(landmark.x) for landmark in landmarks) / landmark_count
            center_y = sum(float(landmark.y) for landmark in landmarks) / landmark_count
            bbox = _bbox_from_landmarks(landmarks, width=width, height=height)

            x_px = int(max(0, min(width - 1, round(center_x * (width - 1)))))
            y_px = int(max(0, min(height - 1, round(center_y * (height - 1)))))

            score = 0.75
            handedness = None
            if index < len(handedness_by_hand) and handedness_by_hand[index]:
                top = handedness_by_hand[index][0]
                score = float(getattr(top, "score", score))
                handedness = (
                    str(
                        getattr(top, "category_name", "")
                        or getattr(top, "display_name", "")
                        or getattr(top, "label", "")
                        or ""
                    ).lower()
                    or None
                )

            candidates.append(
                HandCandidate(
                    x_px=x_px,
                    y_px=y_px,
                    score=score,
                    handedness=handedness,
                    landmark_count=landmark_count,
                    normalized_center_x=center_x,
                    normalized_center_y=center_y,
                    bbox=bbox,
                )
            )

        return candidates


def _has_legacy_hands_api(module: Any) -> bool:
    solutions = getattr(module, "solutions", None)
    hands_module = getattr(solutions, "hands", None)
    return getattr(hands_module, "Hands", None) is not None


def _load_tasks_api() -> tuple[dict[str, Any] | None, str]:
    if mp is None:
        return None, _MEDIAPIPE_IMPORT_ERROR or "MediaPipe import failed."

    try:
        from mediapipe.tasks import python as tasks_python
        from mediapipe.tasks.python import vision
    except Exception as exc:  # pragma: no cover - environment-dependent
        return None, f"MediaPipe Tasks API import failed: {exc}"

    base_options_cls = getattr(tasks_python, "BaseOptions", None)
    if base_options_cls is None:
        try:
            from mediapipe.tasks.python.core.base_options import BaseOptions as base_options_cls
        except Exception as exc:  # pragma: no cover - environment-dependent
            return None, f"MediaPipe Tasks BaseOptions import failed: {exc}"

    landmarker_cls = getattr(vision, "HandLandmarker", None)
    options_cls = getattr(vision, "HandLandmarkerOptions", None)
    if landmarker_cls is None or options_cls is None:
        return None, "MediaPipe Tasks HandLandmarker classes are not available."

    return {
        "base_options_cls": base_options_cls,
        "landmarker_cls": landmarker_cls,
        "options_cls": options_cls,
    }, ""


def _model_asset_status(model_asset_path: str | None) -> str:
    if not model_asset_path:
        return "not_configured"
    if not Path(model_asset_path).exists():
        return "not_found"
    return "configured"


def _clamp_confidence(value: float) -> float:
    return min(1.0, max(0.0, float(value)))


def _bbox_from_landmarks(landmarks: Any, *, width: int, height: int) -> dict[str, float]:
    xs = [float(landmark.x) for landmark in landmarks]
    ys = [float(landmark.y) for landmark in landmarks]
    if not xs or not ys:
        return _point_bbox(x_px=0, y_px=0, width=width, height=height)

    x_min = _clamp_float(min(xs) * float(width), 0.0, float(width))
    y_min = _clamp_float(min(ys) * float(height), 0.0, float(height))
    x_max = _clamp_float(max(xs) * float(width), 0.0, float(width))
    y_max = _clamp_float(max(ys) * float(height), 0.0, float(height))

    if x_max <= x_min:
        x_max = min(float(width), x_min + 1.0)
        x_min = max(0.0, min(x_min, x_max - 1.0))
    if y_max <= y_min:
        y_max = min(float(height), y_min + 1.0)
        y_min = max(0.0, min(y_min, y_max - 1.0))

    return _bbox_dict(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max)


def _point_bbox(*, x_px: int, y_px: int, width: int, height: int) -> dict[str, float]:
    x_min = _clamp_float(float(x_px), 0.0, max(0.0, float(width - 1)))
    y_min = _clamp_float(float(y_px), 0.0, max(0.0, float(height - 1)))
    x_max = min(float(width), x_min + 1.0)
    y_max = min(float(height), y_min + 1.0)
    return _bbox_dict(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max)


def _bbox_dict(*, x_min: float, y_min: float, x_max: float, y_max: float) -> dict[str, float]:
    width = max(0.0, x_max - x_min)
    height = max(0.0, y_max - y_min)
    return {
        "x": float(x_min),
        "y": float(y_min),
        "width": float(width),
        "height": float(height),
        "x_min": float(x_min),
        "y_min": float(y_min),
        "x_max": float(x_max),
        "y_max": float(y_max),
    }


def _clamp_float(value: float, lower: float, upper: float) -> float:
    return min(upper, max(lower, float(value)))


def _frame_dimensions(frame: Any) -> tuple[int, int]:
    shape = getattr(frame, "shape", None)
    if shape is None or len(shape) < 2:
        return 0, 0
    return int(shape[0]), int(shape[1])
