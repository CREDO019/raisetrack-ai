"""Detection adapter interface endpoints (phase-5A)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.models.schemas import (
    DetectionObservationModel,
    DetectionPipelineRunRequest,
    DetectionPipelineRunResponse,
    DetectionStatusResponse,
    FakeDetectionRunRequest,
    FakeDetectionRunResponse,
    DetectionModesResponse,
    DetectionModeRecommendationResponse,
)
from app.services.detection_adapter import DetectionObservation
from app.services.mediapipe_hand_adapter import MediaPipeHandAdapter
from app.services.mock_detection_adapter import FakeDetectionAdapter
from app.services.detection_mode_service import DetectionModeService


router = APIRouter(tags=["detection"])


@router.get("/detection/status", response_model=DetectionStatusResponse)
async def detection_status(request: Request) -> DetectionStatusResponse:
    adapter = getattr(request.app.state, "detection_adapter", None)
    fake_adapter = getattr(request.app.state, "fake_detection_adapter", None)
    mediapipe_adapter = getattr(request.app.state, "mediapipe_hand_adapter", None)
    if mediapipe_adapter is None:
        mediapipe_runtime = MediaPipeHandAdapter.runtime_status()
        mediapipe_available = bool(mediapipe_runtime.get("available", False))
        mediapipe_message = str(mediapipe_runtime.get("message", ""))
        mediapipe_version = MediaPipeHandAdapter.version if mediapipe_available else None
        mediapipe_api = str(mediapipe_runtime.get("api", "none"))
    else:
        mediapipe_status = mediapipe_adapter.get_status()
        mediapipe_available = bool(mediapipe_status.get("available", False))
        mediapipe_message = str(mediapipe_status.get("message", ""))
        mediapipe_version = str(mediapipe_status.get("version", "")) or None
        mediapipe_api = str(mediapipe_status.get("api", "none"))

    available_adapters = [
        DetectionStatusResponse.AdapterAvailability(
            name="fake",
            available=fake_adapter is not None,
            version=getattr(fake_adapter, "version", None),
            api="fake",
            message="Fake adapter available for development-only metadata tests.",
        ),
        DetectionStatusResponse.AdapterAvailability(
            name="mediapipe",
            available=mediapipe_available,
            version=mediapipe_version,
            api=mediapipe_api,
            message=mediapipe_message,
        ),
    ]

    if adapter is None:
        return DetectionStatusResponse(
            enabled=False,
            adapter="none",
            mode="interface_only",
            privacy_mode="metadata_only_no_frame_storage",
            available_adapters=available_adapters,
            message="Detection adapter interface is ready; inference adapters are not enabled.",
        )

    return DetectionStatusResponse(
        enabled=True,
        adapter=getattr(adapter, "name", "unknown"),
        version=getattr(adapter, "version", None),
        mode="interface_only",
        privacy_mode="metadata_only_no_frame_storage",
        available_adapters=available_adapters,
        message="Detection adapter is configured in interface-only mode.",
    )


@router.get("/detection/modes", response_model=DetectionModesResponse)
async def detection_modes(
    request: Request,
    frame_width: int | None = None,
    frame_height: int | None = None,
    person_height_px: int | None = None,
    hand_size_px: int | None = None,
    venue_type: str | None = None,
    camera_distance_level: str | None = None,
) -> DetectionModesResponse:
    # Resolve active mode from app state (default to near_hand_mode)
    adapter = getattr(request.app.state, "detection_adapter", None)
    active_mode = "near_hand_mode"
    if adapter is not None:
        if getattr(adapter, "name", "") == "fake":
            active_mode = "zone_only_mode"

    recommendation = None
    if frame_width is not None and frame_height is not None:
        rec_data = DetectionModeService.recommend_mode(
            frame_width=frame_width,
            frame_height=frame_height,
            estimated_person_height_px=person_height_px,
            estimated_hand_size_px=hand_size_px,
            venue_type=venue_type,
            camera_distance_level=camera_distance_level,
        )
        recommendation = DetectionModeRecommendationResponse(
            recommended_mode=rec_data["recommended_mode"],
            reason=rec_data["reason"],
            confidence=rec_data["confidence"],
            warnings=rec_data["warnings"],
        )

    return DetectionModesResponse(
        available_modes=["near_hand_mode", "mid_pose_mode", "far_raised_hand_mode", "zone_only_mode"],
        active_mode=active_mode,
        recommended_large_hall_mode="far_raised_hand_mode",
        privacy_mode="metadata_only_no_frame_storage",
        recommendation=recommendation,
    )


@router.post("/detection/fake-run", response_model=FakeDetectionRunResponse)
async def detection_fake_run(
    payload: FakeDetectionRunRequest,
    request: Request,
) -> FakeDetectionRunResponse:
    adapter = _resolve_fake_adapter(request, payload)
    observations = adapter.process_frame(frame=None, observed_at=payload.observed_at)
    response_observations = [_to_schema(observation) for observation in observations]
    return FakeDetectionRunResponse(
        accepted=True,
        observations=response_observations,
        count=len(response_observations),
        message="Development-only fake adapter run completed.",
    )


@router.post("/detection/run-once", response_model=DetectionPipelineRunResponse)
async def detection_run_once(
    payload: DetectionPipelineRunRequest,
    request: Request,
) -> DetectionPipelineRunResponse:
    pipeline = getattr(request.app.state, "detection_pipeline", None)
    if pipeline is None:
        return DetectionPipelineRunResponse(
            accepted=False,
            adapter=payload.adapter,
            frame_processed=False,
            observation_count=0,
            results=[],
            queue=request.app.state.queue_service.snapshot(),
            reason="adapter_unavailable",
            message="Detection pipeline is not configured.",
        )

    return pipeline.run_once(
        adapter_name=payload.adapter,
        observed_at=payload.observed_at,
        observations=(
            [_to_observation(item) for item in payload.observations]
            if payload.observations is not None
            else None
        ),
    )


def _resolve_fake_adapter(request: Request, payload: FakeDetectionRunRequest) -> FakeDetectionAdapter:
    if payload.observations:
        return FakeDetectionAdapter(
            seed_observations=[_to_observation(item) for item in payload.observations]
        )

    existing = getattr(request.app.state, "fake_detection_adapter", None)
    if isinstance(existing, FakeDetectionAdapter):
        return existing
    return FakeDetectionAdapter()


def _to_observation(model: DetectionObservationModel) -> DetectionObservation:
    return DetectionObservation(
        source=model.source,
        mode=model.mode,
        zone_id=model.zone_id,
        x=model.x,
        y=model.y,
        hand_raised=model.hand_raised,
        confidence=model.confidence,
        observed_at=model.observed_at,
        metadata=dict(model.metadata),
    )


def _to_schema(observation: DetectionObservation) -> DetectionObservationModel:
    return DetectionObservationModel(
        source=observation.source,
        mode=observation.mode,
        zone_id=observation.zone_id,
        x=observation.x,
        y=observation.y,
        hand_raised=observation.hand_raised,
        confidence=observation.confidence,
        observed_at=observation.observed_at,
        metadata=dict(observation.metadata),
    )
