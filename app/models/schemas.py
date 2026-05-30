"""Pydantic schemas shared by API routes and services."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ZoneType = Literal["seat", "row", "block", "aisle", "ignore"]
EventType = Literal[
    "raise_started",
    "raise_confirmed",
    "raise_lowered",
    "raise_cancelled",
    "request_assigned",
    "request_served",
]
EventState = Literal["IDLE", "CANDIDATE", "ACTIVE_REQUEST", "ASSIGNED", "SERVED", "COOLDOWN"]
DetectionMode = Literal["zone_id", "point"]
DetectionAdapterName = Literal["fake", "mediapipe"]
DetectionMappingMethod = Literal["identity", "scale", "homography"]
DetectionPipelineReason = Literal[
    "camera_not_running",
    "frame_unavailable",
    "adapter_unavailable",
    "model_asset_missing",
    "no_observations",
    "zone_not_found",
    "ignore_zone",
]
CameraLoopLastReason = DetectionPipelineReason | Literal["accepted", "not_run", "error"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Point2D(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)


class ZoneDefinition(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    zone_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    zone_type: ZoneType = Field(default="seat", alias="type")
    polygon: list[tuple[float, float]] = Field(min_length=3)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("polygon")
    @classmethod
    def polygon_points_must_be_valid_and_normalized(
        cls, polygon: list[tuple[float, float]]
    ) -> list[tuple[float, float]]:
        normalized: list[tuple[float, float]] = []
        for point in polygon:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError("Each polygon point must contain exactly x and y.")
            parsed = Point2D(x=float(point[0]), y=float(point[1]))
            normalized.append((parsed.x, parsed.y))
        return normalized


class CoordinateSpace(BaseModel):
    type: Literal["image_pixel"] = "image_pixel"
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class ZoneFile(BaseModel):
    venue_id: str = Field(min_length=1)
    venue_name: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    coordinate_space: CoordinateSpace
    zones: list[ZoneDefinition] = Field(default_factory=list)

    @field_validator("zones")
    @classmethod
    def zone_ids_must_be_unique(cls, zones: list[ZoneDefinition]) -> list[ZoneDefinition]:
        seen: set[str] = set()
        duplicates: set[str] = set()
        for zone in zones:
            if zone.zone_id in seen:
                duplicates.add(zone.zone_id)
            seen.add(zone.zone_id)
        if duplicates:
            duplicate_text = ", ".join(sorted(duplicates))
            raise ValueError(f"Duplicate zone_id value(s): {duplicate_text}")
        return zones


class CalibrationTargetSpace(BaseModel):
    type: Literal["stage_plane"] = "stage_plane"
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    unit: str = Field(default="pixel", min_length=1)


class CalibrationPoint(BaseModel):
    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    image: tuple[float, float]
    target: tuple[float, float]

    @field_validator("image", "target")
    @classmethod
    def point_must_be_two_non_negative_numbers(
        cls, value: tuple[float, float]
    ) -> tuple[float, float]:
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise ValueError("Point must contain exactly x and y.")
        x = float(value[0])
        y = float(value[1])
        if x < 0 or y < 0:
            raise ValueError("Point coordinates must be non-negative.")
        return (x, y)


class CalibrationFile(BaseModel):
    calibration_id: str = Field(min_length=1)
    venue_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    coordinate_space: CoordinateSpace
    target_space: CalibrationTargetSpace
    points: list[CalibrationPoint] = Field(min_length=4)
    privacy_mode: Literal["metadata_only_no_frame_storage"]
    purpose: str = Field(min_length=1)

    @field_validator("points")
    @classmethod
    def point_ids_must_be_unique(cls, points: list[CalibrationPoint]) -> list[CalibrationPoint]:
        seen: set[str] = set()
        duplicates: set[str] = set()
        for point in points:
            if point.id in seen:
                duplicates.add(point.id)
            seen.add(point.id)
        if duplicates:
            duplicate_text = ", ".join(sorted(duplicates))
            raise ValueError(f"Duplicate calibration point id(s): {duplicate_text}")
        return points

    @field_validator("purpose")
    @classmethod
    def purpose_must_disallow_identity_tracking(cls, purpose: str) -> str:
        normalized = purpose.strip().lower()
        if not normalized:
            raise ValueError("purpose must not be empty.")

        has_identity_phrase = "identity_tracking" in normalized or "identity tracking" in normalized
        explicit_no_identity = "no_identity_tracking" in normalized or "no identity tracking" in normalized
        if has_identity_phrase and not explicit_no_identity:
            raise ValueError("purpose must not enable identity tracking.")
        return purpose


class HandObservationRequest(BaseModel):
    zone_id: str = Field(min_length=1)
    hand_raised: bool
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    observed_at: datetime | None = None


class MockDetectionRequest(BaseModel):
    zone_id: str | None = Field(default=None, min_length=1)
    x: float | None = Field(default=None, ge=0)
    y: float | None = Field(default=None, ge=0)
    hand_raised: bool | None = None
    hand_candidate: bool | None = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    observed_at: datetime | None = None
    include_ignore_zones: bool = False

    @model_validator(mode="after")
    def validate_input_mode(self) -> "MockDetectionRequest":
        has_zone = self.zone_id is not None and self.zone_id.strip() != ""
        has_x = self.x is not None
        has_y = self.y is not None

        if has_x != has_y:
            raise ValueError("Both x and y must be provided together.")
        if not has_zone and not (has_x and has_y):
            raise ValueError("Provide zone_id or both x and y.")

        if self.hand_raised is None and self.hand_candidate is None:
            raise ValueError("Provide hand_raised or hand_candidate.")
        if (
            self.hand_raised is not None
            and self.hand_candidate is not None
            and self.hand_raised != self.hand_candidate
        ):
            raise ValueError("hand_raised and hand_candidate conflict.")
        return self

    def resolved_hand_raised(self) -> bool:
        if self.hand_raised is not None:
            return self.hand_raised
        return bool(self.hand_candidate)


class MockSequenceRequest(BaseModel):
    sequence: list[MockDetectionRequest] = Field(min_length=1)


class ZoneHitTestRequest(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    include_ignore_zones: bool = False


class ZoneHitTestResponse(BaseModel):
    x: float
    y: float
    hit: bool
    zone_id: str | None = None
    label: str | None = None
    zone_type: ZoneType | None = None
    multiple_matches: bool = False
    matched_zone_ids: list[str] = Field(default_factory=list)


class ZoneListResponse(BaseModel):
    venue_id: str
    venue_name: str
    camera_id: str
    coordinate_space: CoordinateSpace
    zones: list[ZoneDefinition]


class ZoneDetailResponse(BaseModel):
    venue_id: str
    venue_name: str
    camera_id: str
    coordinate_space: CoordinateSpace
    zone: ZoneDefinition


class ZoneReloadResponse(BaseModel):
    success: bool
    message: str
    zone_count: int


class RaiseEventMetadata(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    zone_id: str = Field(min_length=1)
    event_type: EventType
    observed_at: datetime = Field(default_factory=utc_now)
    raise_count: int | None = Field(default=None, ge=0)
    source: str = "state_machine"


class EventSnapshotResponse(BaseModel):
    zone_id: str
    state: EventState
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    active_since: datetime | None = None
    duration_ms: int = Field(ge=0)
    raise_count: int = Field(ge=0)
    confidence: float = Field(ge=0.0, le=1.0)
    last_event_id: str | None = None
    cooldown_until: datetime | None = None


class EventStateTransitionResponse(BaseModel):
    snapshot: EventSnapshotResponse
    emitted_events: list[RaiseEventMetadata]


class ActiveEventsResponse(BaseModel):
    active: list[EventSnapshotResponse]
    count: int = Field(ge=0)


class EventSummaryResponse(BaseModel):
    events: list[EventSnapshotResponse]
    count: int = Field(ge=0)


class AssignEventRequest(BaseModel):
    observed_at: datetime | None = None


class MarkServedRequest(BaseModel):
    observed_at: datetime | None = None


class QueueItem(BaseModel):
    zone_id: str
    state: EventState
    raise_count: int
    active_since: datetime | None = None
    duration_ms: int = Field(ge=0)
    confidence: float = Field(ge=0.0, le=1.0)
    priority_rank: int = Field(ge=1)


class QueueSnapshot(BaseModel):
    items: list[QueueItem]
    count: int = Field(ge=0)
    counts: dict[str, int] = Field(default_factory=dict)
    # Backward-compatible mirror of items for existing dashboard code.
    queue: list[QueueItem] = Field(default_factory=list)


class MockDetectionZoneHit(BaseModel):
    hit: bool
    zone_id: str | None = None
    label: str | None = None
    zone_type: ZoneType | None = None
    multiple_matches: bool = False
    matched_zone_ids: list[str] = Field(default_factory=list)


class MockQueuePreview(BaseModel):
    items: list[QueueItem]
    count: int = Field(ge=0)


class MockDetectionResponse(BaseModel):
    accepted: bool
    source: Literal["mock"] = "mock"
    mode: Literal["zone_id", "point"]
    zone_resolution: Literal["zone_id", "point", "zone_id_precedence"] = "zone_id"
    zone_hit: MockDetectionZoneHit
    event: EventSnapshotResponse | None = None
    queue: MockQueuePreview
    message: str = ""


class MockSequenceResponse(BaseModel):
    results: list[MockDetectionResponse]
    final_active: list[EventSnapshotResponse]
    final_queue: MockQueuePreview
    count: int = Field(ge=0)


class DetectionObservationModel(BaseModel):
    source: str = Field(min_length=1)
    mode: DetectionMode
    zone_id: str | None = None
    x: float | None = Field(default=None, ge=0)
    y: float | None = Field(default=None, ge=0)
    hand_raised: bool
    confidence: float = Field(ge=0.0, le=1.0)
    observed_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_mode_fields(self) -> "DetectionObservationModel":
        if self.mode == "zone_id":
            if not self.zone_id:
                raise ValueError("zone_id is required when mode is zone_id.")
            return self

        if self.mode == "point":
            if self.x is None or self.y is None:
                raise ValueError("x and y are required when mode is point.")
            return self

        raise ValueError("Unsupported detection mode.")


class HandBoundingBox(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    width: float = Field(ge=0)
    height: float = Field(ge=0)
    x_min: float = Field(ge=0)
    y_min: float = Field(ge=0)
    x_max: float = Field(ge=0)
    y_max: float = Field(ge=0)


class DetectionOverlayMetadata(BaseModel):
    has_detection: bool
    type: Literal["hand"] = "hand"
    bbox: HandBoundingBox | None = None
    center: Point2D | None = None
    mapped_center: Point2D | None = None
    zone_id: str | None = None
    zone_hit: bool = False
    hand_raised: bool
    confidence: float = Field(ge=0.0, le=1.0)
    mapping_method: DetectionMappingMethod = "identity"


class DetectionStatusResponse(BaseModel):
    class AdapterAvailability(BaseModel):
        name: str
        available: bool
        message: str = ""
        version: str | None = None
        api: str | None = None

    enabled: bool
    adapter: str
    mode: Literal["interface_only", "fake", "unconfigured"] = "interface_only"
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    version: str | None = None
    available_adapters: list[AdapterAvailability] = Field(default_factory=list)
    message: str = ""


class DetectionModeRecommendationResponse(BaseModel):
    recommended_mode: str
    reason: str
    confidence: float = Field(ge=0.0, le=1.0)
    warnings: list[str] = Field(default_factory=list)


class DetectionModesResponse(BaseModel):
    available_modes: list[str] = Field(default_factory=list)
    active_mode: str
    recommended_large_hall_mode: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    recommendation: DetectionModeRecommendationResponse | None = None


class FakeDetectionRunRequest(BaseModel):
    observations: list[DetectionObservationModel] | None = None
    observed_at: datetime | None = None


class FakeDetectionRunResponse(BaseModel):
    accepted: bool
    source: Literal["fake_adapter"] = "fake_adapter"
    mode: Literal["interface_only"] = "interface_only"
    observations: list[DetectionObservationModel]
    count: int = Field(ge=0)
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    message: str = ""


class DetectionPipelineRunRequest(BaseModel):
    adapter: DetectionAdapterName = "mediapipe"
    observations: list[DetectionObservationModel] | None = None
    observed_at: datetime | None = None


class DetectionPipelineItemResult(BaseModel):
    observation: DetectionObservationModel
    zone_hit: MockDetectionZoneHit
    overlay: DetectionOverlayMetadata | None = None
    event: EventSnapshotResponse | None = None
    accepted: bool
    reason: DetectionPipelineReason | None = None


class DetectionPipelineRunResponse(BaseModel):
    accepted: bool
    adapter: DetectionAdapterName
    frame_processed: bool
    observation_count: int = Field(ge=0)
    results: list[DetectionPipelineItemResult] = Field(default_factory=list)
    queue: QueueSnapshot
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    reason: DetectionPipelineReason | None = None
    message: str = ""


class CameraLoopConfigureRequest(BaseModel):
    adapter: DetectionAdapterName = "mediapipe"
    interval_ms: int = Field(default=1000, ge=1)
    max_iterations: int | None = Field(default=None, ge=1)


class CameraLoopStatusResponse(BaseModel):
    running: bool
    adapter: DetectionAdapterName
    interval_ms: int = Field(ge=100)
    max_iterations: int | None = Field(default=None, ge=1)
    tick_count: int = Field(ge=0)
    accepted_count: int = Field(ge=0)
    last_reason: CameraLoopLastReason | None = None
    last_error: str | None = None
    last_run_at: datetime | None = None
    last_results: list[DetectionPipelineRunResponse] = Field(default_factory=list)
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class CameraLoopTickResponse(BaseModel):
    status: CameraLoopStatusResponse
    result: DetectionPipelineRunResponse
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    privacy_mode: Literal["metadata_only"]
    camera_enabled: bool
    zones_loaded: int
    storage: Literal["ok", "unavailable"]


class CameraConfigureRequest(BaseModel):
    source: int | str
    width: int | None = Field(default=None, ge=1)
    height: int | None = Field(default=None, ge=1)
    fps: int | None = Field(default=None, ge=1)
    buffer_size: int | None = Field(default=None, ge=1)
    fourcc: str | None = Field(default=None)


class CameraStatusResponse(BaseModel):
    status: Literal[
        "not_started",
        "configured",
        "starting",
        "running",
        "unavailable",
        "stopped",
        "error",
    ]
    source_type: Literal["webcam", "rtsp", "file", "unknown"]
    is_running: bool
    message: str
    last_error: str | None = None
    source_display: str | None = None
    requested_width: int | None = None
    requested_height: int | None = None
    requested_fps: int | None = None
    actual_width: int | None = None
    actual_height: int | None = None
    actual_fps: int | None = None
    backend_name: str | None = None
    buffer_size: int | None = None
    fourcc: str | None = None
    performance_mode: str | None = None
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class CalibrationStatusResponse(BaseModel):
    loaded: bool
    calibration_id: str | None = None
    point_count: int = Field(ge=0)
    homography_enabled: bool = False
    homography_ready: bool = False
    homography_method: str | None = None
    reprojection_error_mean: float | None = Field(default=None, ge=0)
    reprojection_error_max: float | None = Field(default=None, ge=0)
    warnings: list[str] = Field(default_factory=list)
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    message: str


class CalibrationPointsResponse(BaseModel):
    points: list[CalibrationPoint] = Field(default_factory=list)
    count: int = Field(ge=0)
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class CalibrationMapPointRequest(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    method: Literal["auto", "identity_placeholder", "homography"] = "auto"


class CalibrationMapPointResponse(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    mapped_x: float = Field(ge=0)
    mapped_y: float = Field(ge=0)
    method: Literal["identity_placeholder", "homography"] = "identity_placeholder"
    homography_enabled: bool = False
    homography_ready: bool = False
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class CalibrationHomographyResponse(BaseModel):
    enabled: bool
    ready: bool
    method: str | None = None
    matrix: list[list[float]] | None = None
    point_count: int = Field(ge=0)
    reprojection_error_mean: float | None = Field(default=None, ge=0)
    reprojection_error_max: float | None = Field(default=None, ge=0)
    warnings: list[str] = Field(default_factory=list)
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class DemoStatusResponse(BaseModel):
    ready: bool
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    queue_count: int = Field(ge=0)
    calibration_loaded: bool
    homography_ready: bool
    preview_policy: str
    message: str


class DemoReportResponse(BaseModel):
    generated_at: datetime
    project_version: str
    ready: bool
    message: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    total_zones: int = Field(ge=0)
    active_queue_count: int = Field(ge=0)
    event_counts_by_state: dict[str, int] = Field(default_factory=dict)
    raise_counts_by_zone: dict[str, int] = Field(default_factory=dict)
    calibration_loaded: bool
    homography_enabled: bool
    homography_ready: bool
    homography_method: str | None = None
    reprojection_error_mean: float | None = Field(default=None, ge=0)
    reprojection_error_max: float | None = Field(default=None, ge=0)
    preview_enabled: bool
    preview_audit_count: int = Field(ge=0)
    raw_endpoint_policy: dict[str, str] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    operator_summary: dict[str, Any] = Field(default_factory=dict)
    privacy_summary: dict[str, Any] = Field(default_factory=dict)
    calibration_summary: dict[str, Any] = Field(default_factory=dict)
    queue_summary: dict[str, Any] = Field(default_factory=dict)


class MediaPreviewStatusResponse(BaseModel):
    enabled: bool
    local_only: bool
    require_token: bool
    operator_consent_required: bool
    snapshot_allowed: bool
    stream_allowed: bool
    recording_allowed: bool
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    message: str


class MediaPreviewHandshakeResponse(BaseModel):
    """Metadata-only handshake result. Never contains frame/image/video/base64."""

    allowed: bool
    reason: str
    message: str
    # Policy context fields (all optional — omitted when preview is disabled early)
    enabled: bool | None = None
    local_only: bool | None = None
    token_required: bool | None = None
    operator_consent_required: bool | None = None
    local_client: bool | None = None
    token_present: bool | None = None
    operator_consent: bool | None = None
    # preview_mode only present on successful handshake
    preview_mode: Literal["metadata_only_handshake"] | None = None
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class MediaPreviewMjpegDeniedResponse(BaseModel):
    """Metadata-only denial for /media-preview/mjpeg.

    Evre 9C: Returned as 403/503 JSON when any access gate fails.
    NEVER contains frame, image, video, or base64 data.
    """

    allowed: Literal[False] = False
    reason: str
    message: str
    stream_allowed_config: bool | None = None
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class MediaPreviewSessionResponse(BaseModel):
    """Response from POST /media-preview/session.

    Evre 9D: Contains a short-lived session_id that the dashboard uses
    as a query parameter for GET /media-preview/mjpeg.

    TOKEN VALUE IS NEVER INCLUDED IN THIS RESPONSE.
    No frame, image, video, or base64 data.
    """

    created: bool
    session_id: str | None = None
    expires_in_seconds: int | None = None
    reason: str | None = None
    message: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


# ── Evre 9E: Session lifecycle schemas ───────────────────────────────────────


class MediaPreviewSessionRefreshRequest(BaseModel):
    """Request body for POST /media-preview/session/refresh."""

    session_id: str


class MediaPreviewSessionRefreshResponse(BaseModel):
    """Response from POST /media-preview/session/refresh.

    TOKEN VALUE IS NEVER INCLUDED.
    No frame, image, video, or base64 data.
    """

    refreshed: bool
    session_id: str | None = None
    expires_in_seconds: int | None = None
    reason: str | None = None
    message: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class MediaPreviewSessionRevokeRequest(BaseModel):
    """Request body for POST /media-preview/session/revoke."""

    session_id: str


class MediaPreviewSessionRevokeResponse(BaseModel):
    """Response from POST /media-preview/session/revoke.

    TOKEN VALUE IS NEVER INCLUDED.
    No frame, image, video, or base64 data.
    """

    revoked: bool
    message: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class MediaPreviewSessionStatusResponse(BaseModel):
    """Response from GET /media-preview/session/status.

    TOKEN VALUE IS NEVER INCLUDED.
    No frame, image, video, or base64 data.
    """

    valid: bool
    expires_in_seconds: int | None = None
    client_bound: bool
    reason: str | None = None
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


# ── Evre 9E: Audit schemas ────────────────────────────────────────────────────


class MediaPreviewAuditEventResponse(BaseModel):
    """A single audit event (metadata-only).

    TOKEN VALUE IS NEVER INCLUDED.
    FRAME/IMAGE/VIDEO/BASE64 IS NEVER INCLUDED.
    session_id is masked (first 8 chars + ellipsis).
    client_host is normalized to 'local' or 'non-local'.
    """

    audit_id: str
    request_type: str
    decision: str
    reason: str
    local_client: bool
    token_present: bool
    operator_consent: bool
    preview_enabled: bool
    stream_allowed: bool
    session_id_masked: str | None = None
    client_host_masked: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class MediaPreviewAuditRecentResponse(BaseModel):
    """Response from GET /media-preview/audit/recent.

    TOKEN VALUE IS NEVER INCLUDED.
    FRAME/IMAGE/VIDEO/BASE64 IS NEVER INCLUDED.
    """

    events: list[MediaPreviewAuditEventResponse]
    count: int
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


# Backward-compatible aliases for internal modules that still reference old names.
Point = Point2D
Zone = ZoneDefinition
ZonesFile = ZoneFile
HandRaiseState = EventState
ObservationInput = HandObservationRequest
EventStateSnapshot = EventSnapshotResponse
MockDetectionInput = MockDetectionRequest
QueueEntry = QueueItem


class DashboardAuthStatusResponse(BaseModel):
    enabled: bool
    local_only: bool
    token_required: bool
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    message: str


class DashboardAuthVerifyResponse(BaseModel):
    allowed: bool
    reason: str
    message: str
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"


class FieldPilotStatusResponse(BaseModel):
    available: bool
    decision_level: str
    overall_score: int
    privacy_mode: Literal["metadata_only_no_frame_storage"] = "metadata_only_no_frame_storage"
    message: str


class FieldPilotSummaryResponse(BaseModel):
    decision_level: str
    overall_score: int
    venue_type: str
    measured_preview_fps: int
    test_point_count: int
    ready_points: int
    partial_points: int
    not_ready_points: int
    recommended_next_action: str
    privacy_confirmed: bool
    no_recording_confirmed: bool
    no_identity_tracking_confirmed: bool


class FieldPilotReportResponse(BaseModel):
    report_version: str | None = None
    venue_type: str | None = None
    test_date: str | None = None
    camera_device: str | None = None
    resolution: dict[str, int] | None = None
    target_fps: int | None = None
    measured_preview_fps: int | None = None
    lighting_condition: str | None = None
    privacy_confirmed: bool
    no_recording_confirmed: bool
    no_identity_tracking_confirmed: bool
    test_points: list[dict[str, Any]] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    overall_score: int | None = None
    decision: str | None = None
    warnings: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)

