"""Single-frame detection pipeline (phase-5C, memory-only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.models.schemas import (
    DetectionAdapterName,
    DetectionOverlayMetadata,
    DetectionObservationModel,
    DetectionPipelineItemResult,
    DetectionPipelineRunResponse,
    DetectionPipelineReason,
    MockDetectionZoneHit,
)
from app.services.camera_service import CameraService
from app.services.calibration_service import CalibrationService
from app.services.coordinate_mapper import CoordinateMapper, CoordinateMappingResult
from app.services.detection_adapter import DetectionObservation
from app.services.event_state_machine import HandRaiseStateMachine
from app.services.mediapipe_hand_adapter import MediaPipeHandAdapter
from app.services.mock_detection_adapter import FakeDetectionAdapter
from app.services.queue_service import QueueService
from app.services.zone_service import ZoneService


@dataclass(frozen=True)
class PointMappingChain:
    hit_x: float
    hit_y: float
    metadata: dict[str, Any]


class DetectionPipeline:
    """Runs one in-memory frame through adapter -> zone -> event -> queue."""

    def __init__(
        self,
        *,
        camera_service: CameraService,
        zone_service: ZoneService,
        event_state_machine: HandRaiseStateMachine,
        queue_service: QueueService,
        calibration_service: CalibrationService | None = None,
        fake_adapter: FakeDetectionAdapter | None = None,
        mediapipe_adapter: MediaPipeHandAdapter | None = None,
    ) -> None:
        self.camera_service = camera_service
        self.zone_service = zone_service
        self.event_state_machine = event_state_machine
        self.queue_service = queue_service
        self.calibration_service = calibration_service or CalibrationService()
        self.fake_adapter = fake_adapter
        self.mediapipe_adapter = mediapipe_adapter

    def run_once(
        self,
        adapter_name: DetectionAdapterName = "mediapipe",
        observed_at: datetime | None = None,
        observations: list[DetectionObservation] | None = None,
    ) -> DetectionPipelineRunResponse:
        if observations is not None:
            if adapter_name != "fake":
                return self._controlled_result(
                    adapter=adapter_name,
                    reason="adapter_unavailable",
                    message="Seed observations are supported only for fake adapter runs.",
                )
            return self._run_observations(
                adapter_name=adapter_name,
                observations=observations,
                observed_at=observed_at,
                frame_processed=True,
                message="Seed observations processed through detection pipeline.",
            )

        if not self.camera_service.is_running():
            return self._controlled_result(
                adapter=adapter_name,
                reason="camera_not_running",
                message="Camera is not running. Start camera before detection run.",
            )

        adapter, unavailable_message, unavailable_reason = self._resolve_adapter(adapter_name)
        if adapter is None:
            return self._controlled_result(
                adapter=adapter_name,
                reason=unavailable_reason,
                message=unavailable_message or "Selected adapter is unavailable.",
            )

        frame = self.camera_service.read_frame()
        if frame is None:
            return self._controlled_result(
                adapter=adapter_name,
                reason="frame_unavailable",
                message="Frame is unavailable from camera service.",
            )

        return self._run_observations(
            adapter_name=adapter_name,
            observations=adapter.process_frame(frame, observed_at=observed_at),
            observed_at=observed_at,
            frame_processed=True,
            message="Frame processed through detection pipeline.",
        )

    def _run_observations(
        self,
        *,
        adapter_name: DetectionAdapterName,
        observations: list[DetectionObservation],
        observed_at: datetime | None,
        frame_processed: bool,
        message: str,
    ) -> DetectionPipelineRunResponse:
        if not observations:
            return DetectionPipelineRunResponse(
                accepted=False,
                adapter=adapter_name,
                frame_processed=frame_processed,
                observation_count=0,
                results=[],
                queue=self.queue_service.snapshot(),
                reason="no_observations",
                message="Adapter returned no observations.",
            )

        processed_items: list[DetectionPipelineItemResult] = []
        accepted_any = False
        for observation in observations:
            item = self._process_observation(
                observation=observation,
                observed_at=observed_at,
            )
            processed_items.append(item)
            accepted_any = accepted_any or item.accepted

        reason: DetectionPipelineReason | None = None
        if not accepted_any:
            reason = next((item.reason for item in processed_items if item.reason is not None), None)

        return DetectionPipelineRunResponse(
            accepted=accepted_any,
            adapter=adapter_name,
            frame_processed=frame_processed,
            observation_count=len(observations),
            results=processed_items,
            queue=self.queue_service.snapshot(),
            reason=reason,
            message=message,
        )

    def _resolve_adapter(
        self,
        adapter_name: DetectionAdapterName,
    ) -> tuple[Any | None, str, DetectionPipelineReason]:
        if adapter_name == "fake":
            if self.fake_adapter is None:
                return None, "Fake adapter is not configured.", "adapter_unavailable"
            return self.fake_adapter, "", "adapter_unavailable"

        if adapter_name == "mediapipe":
            if self.mediapipe_adapter is None:
                return None, "MediaPipe adapter is not configured.", "adapter_unavailable"
            status = self.mediapipe_adapter.get_status()
            if not status.get("available", False):
                message = str(status.get("message", "MediaPipe adapter unavailable."))
                return None, message, _mediapipe_unavailable_reason(message)
            return self.mediapipe_adapter, "", "adapter_unavailable"

        return None, "Unsupported adapter.", "adapter_unavailable"

    def _process_observation(
        self,
        *,
        observation: DetectionObservation,
        observed_at: datetime | None,
    ) -> DetectionPipelineItemResult:
        observation_metadata = dict(observation.metadata)
        mapping_chain: PointMappingChain | None = None
        if observation.mode == "point":
            mapping_chain = self._point_mapping_chain_for_observation(observation)
            observation_metadata.update(mapping_chain.metadata)

        observation_model = DetectionObservationModel(
            source=observation.source,
            mode=observation.mode,
            zone_id=observation.zone_id,
            x=observation.x,
            y=observation.y,
            hand_raised=observation.hand_raised,
            confidence=observation.confidence,
            observed_at=observation.observed_at,
            metadata=observation_metadata,
        )

        resolved_zone_id: str | None = None
        zone_hit: MockDetectionZoneHit
        reason: DetectionPipelineReason | None = None

        if observation.mode == "zone_id":
            zone = self.zone_service.get_zone(observation.zone_id or "")
            if zone is None:
                zone_hit = MockDetectionZoneHit(hit=False)
                reason = "zone_not_found"
            elif zone.zone_type == "ignore":
                zone_hit = MockDetectionZoneHit(
                    hit=True,
                    zone_id=zone.zone_id,
                    label=zone.label,
                    zone_type=zone.zone_type,
                    multiple_matches=False,
                    matched_zone_ids=[zone.zone_id],
                )
                reason = "ignore_zone"
            else:
                zone_hit = MockDetectionZoneHit(
                    hit=True,
                    zone_id=zone.zone_id,
                    label=zone.label,
                    zone_type=zone.zone_type,
                    multiple_matches=False,
                    matched_zone_ids=[zone.zone_id],
                )
                resolved_zone_id = zone.zone_id
        else:
            hit_x = mapping_chain.hit_x if mapping_chain is not None else float(observation.x)
            hit_y = mapping_chain.hit_y if mapping_chain is not None else float(observation.y)
            primary_match = self.zone_service.point_in_zone(
                hit_x,
                hit_y,
                include_ignore_zones=False,
            )
            if primary_match.zone is not None:
                zone_hit = MockDetectionZoneHit(
                    hit=True,
                    zone_id=primary_match.zone.zone_id,
                    label=primary_match.zone.label,
                    zone_type=primary_match.zone.zone_type,
                    multiple_matches=primary_match.multiple_matches,
                    matched_zone_ids=primary_match.matched_zone_ids,
                )
                resolved_zone_id = primary_match.zone.zone_id
            else:
                ignore_match = self.zone_service.point_in_zone(
                    hit_x,
                    hit_y,
                    include_ignore_zones=True,
                )
                if ignore_match.zone is not None and ignore_match.zone.zone_type == "ignore":
                    zone_hit = MockDetectionZoneHit(
                        hit=True,
                        zone_id=ignore_match.zone.zone_id,
                        label=ignore_match.zone.label,
                        zone_type=ignore_match.zone.zone_type,
                        multiple_matches=ignore_match.multiple_matches,
                        matched_zone_ids=ignore_match.matched_zone_ids,
                    )
                    reason = "ignore_zone"
                else:
                    zone_hit = MockDetectionZoneHit(hit=False)
                    reason = "zone_not_found"

        if resolved_zone_id is None:
            overlay = self._overlay_for_observation(
                observation=observation_model,
                zone_hit=zone_hit,
                mapping_chain=mapping_chain,
            )
            return DetectionPipelineItemResult(
                observation=observation_model,
                zone_hit=zone_hit,
                overlay=overlay,
                event=None,
                accepted=False,
                reason=reason,
            )

        event_result = self.event_state_machine.process_observation(
            zone_id=resolved_zone_id,
            hand_raised=observation.hand_raised,
            confidence=observation.confidence,
            observed_at=observed_at or observation.observed_at,
        )
        return DetectionPipelineItemResult(
            observation=observation_model,
            zone_hit=zone_hit,
            overlay=self._overlay_for_observation(
                observation=observation_model,
                zone_hit=zone_hit,
                mapping_chain=mapping_chain,
            ),
            event=event_result.snapshot,
            accepted=True,
            reason=None,
        )

    def _overlay_for_observation(
        self,
        *,
        observation: DetectionObservationModel,
        zone_hit: MockDetectionZoneHit,
        mapping_chain: PointMappingChain | None,
    ) -> DetectionOverlayMetadata:
        metadata = dict(observation.metadata)
        center = _point_dict(observation.x, observation.y)
        mapped_center = None
        if mapping_chain is not None:
            mapped_center = {"x": float(mapping_chain.hit_x), "y": float(mapping_chain.hit_y)}
        else:
            mapped_center = center

        return DetectionOverlayMetadata(
            has_detection=True,
            type="hand",
            bbox=_safe_bbox(metadata.get("bbox")),
            center=center,
            mapped_center=mapped_center,
            zone_id=zone_hit.zone_id,
            zone_hit=bool(zone_hit.hit),
            hand_raised=bool(observation.hand_raised),
            confidence=float(observation.confidence),
            mapping_method=_safe_mapping_method(metadata.get("mapping_method")),
        )

    def _controlled_result(
        self,
        *,
        adapter: DetectionAdapterName,
        reason: DetectionPipelineReason,
        message: str,
    ) -> DetectionPipelineRunResponse:
        queue_snapshot = self.queue_service.snapshot()
        return DetectionPipelineRunResponse(
            accepted=False,
            adapter=adapter,
            frame_processed=False,
            observation_count=0,
            results=[],
            queue=queue_snapshot,
            reason=reason,
            message=message,
        )

    def _point_mapping_chain_for_observation(
        self,
        observation: DetectionObservation,
    ) -> PointMappingChain:
        zone_space = self.zone_service.coordinate_space
        observation_metadata = dict(observation.metadata)
        original_x = float(observation.x)
        original_y = float(observation.y)
        source_width = _optional_positive_float(observation_metadata.get("frame_width"))
        source_height = _optional_positive_float(observation_metadata.get("frame_height"))

        zone_mapping = CoordinateMapper.maybe_map_point_if_needed(
            x=original_x,
            y=original_y,
            source_width=source_width,
            source_height=source_height,
            target_width=float(zone_space.width),
            target_height=float(zone_space.height),
            clamp=False,
        )
        mapping_summary = self.calibration_service.mapping_summary()
        homography_enabled = bool(mapping_summary.get("homography_enabled", False))
        homography_ready = bool(mapping_summary.get("homography_ready", False))
        use_homography = homography_enabled and homography_ready and self.calibration_service.is_homography_ready()

        homography_input_mapping: CoordinateMappingResult = zone_mapping
        if use_homography:
            coordinate_space = mapping_summary.get("coordinate_space")
            coordinate_width = _optional_positive_float((coordinate_space or {}).get("width"))
            coordinate_height = _optional_positive_float((coordinate_space or {}).get("height"))
            if coordinate_width is not None and coordinate_height is not None:
                homography_input_mapping = CoordinateMapper.maybe_map_point_if_needed(
                    x=original_x,
                    y=original_y,
                    source_width=source_width,
                    source_height=source_height,
                    target_width=coordinate_width,
                    target_height=coordinate_height,
                    clamp=False,
                )

        hit_x = zone_mapping.mapped_x
        hit_y = zone_mapping.mapped_y
        mapping_method = "scale" if zone_mapping.coordinate_mapped else "identity"
        homography_mapped_x: float | None = None
        homography_mapped_y: float | None = None
        coordinate_space_mismatch = False

        if use_homography:
            homography_result = self.calibration_service.map_point_auto(
                homography_input_mapping.mapped_x,
                homography_input_mapping.mapped_y,
            )
            if homography_result.method == "homography":
                homography_mapped_x = homography_result.mapped_x
                homography_mapped_y = homography_result.mapped_y
                coordinate_space_mismatch = not self.calibration_service.target_space_matches_zone_space(
                    zone_space
                )
                if not coordinate_space_mismatch:
                    hit_x = homography_mapped_x
                    hit_y = homography_mapped_y
                    mapping_method = "homography"

        coordinate_mapped = mapping_method == "homography" or zone_mapping.coordinate_mapped
        metadata = {
            "original_x": original_x,
            "original_y": original_y,
            "scale_mapped_x": homography_input_mapping.mapped_x,
            "scale_mapped_y": homography_input_mapping.mapped_y,
            "homography_mapped_x": homography_mapped_x,
            "homography_mapped_y": homography_mapped_y,
            "mapped_x": hit_x,
            "mapped_y": hit_y,
            "source_width": source_width,
            "source_height": source_height,
            "scale_x": homography_input_mapping.scale_x,
            "scale_y": homography_input_mapping.scale_y,
            "target_width": float(zone_space.width),
            "target_height": float(zone_space.height),
            "coordinate_mapped": coordinate_mapped,
            "mapping_method": mapping_method,
            "homography_enabled": homography_enabled,
            "homography_ready": homography_ready,
            "coordinate_space_mismatch": coordinate_space_mismatch,
        }
        return PointMappingChain(hit_x=hit_x, hit_y=hit_y, metadata=metadata)


def _mediapipe_unavailable_reason(message: str) -> DetectionPipelineReason:
    normalized = message.lower()
    if "model asset" in normalized and (
        "not configured" in normalized or "not found" in normalized
    ):
        return "model_asset_missing"
    return "adapter_unavailable"


def _optional_positive_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _optional_non_negative_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed >= 0 else None


def _point_dict(x: Any, y: Any) -> dict[str, float] | None:
    parsed_x = _optional_non_negative_float(x)
    parsed_y = _optional_non_negative_float(y)
    if parsed_x is None or parsed_y is None:
        return None
    return {"x": parsed_x, "y": parsed_y}


def _safe_bbox(value: Any) -> dict[str, float] | None:
    if not isinstance(value, dict):
        return None
    required = ("x", "y", "width", "height", "x_min", "y_min", "x_max", "y_max")
    parsed: dict[str, float] = {}
    for key in required:
        number = _optional_non_negative_float(value.get(key))
        if number is None:
            return None
        parsed[key] = number
    return parsed


def _safe_mapping_method(value: Any) -> str:
    method = str(value or "identity").strip().lower()
    if method in {"identity", "scale", "homography"}:
        return method
    return "identity"
