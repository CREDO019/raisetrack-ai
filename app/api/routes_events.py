"""Metadata-only event endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Depends

from app.api.websocket import broadcast_event
from app.services.dashboard_auth_service import require_dashboard_control_access
from app.models.schemas import (
    ActiveEventsResponse,
    AssignEventRequest,
    EventSnapshotResponse,
    EventSummaryResponse,
    HandObservationRequest,
    MarkServedRequest,
    MockDetectionRequest,
    MockDetectionResponse,
    MockDetectionZoneHit,
    MockQueuePreview,
    MockSequenceRequest,
    MockSequenceResponse,
    QueueSnapshot,
    RaiseEventMetadata,
)


router = APIRouter(tags=["events"])


@router.get("/events", response_model=list[RaiseEventMetadata])
async def list_events(
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[RaiseEventMetadata]:
    return request.app.state.storage_service.list_events(limit=limit)


@router.get("/queue", response_model=QueueSnapshot)
async def get_queue(request: Request) -> QueueSnapshot:
    return request.app.state.queue_service.snapshot()


@router.get("/events/active", response_model=ActiveEventsResponse)
async def active_events(request: Request) -> ActiveEventsResponse:
    active = request.app.state.event_state_machine.active_requests(include_assigned=True)
    return ActiveEventsResponse(active=active, count=len(active))


@router.get("/events/summary", response_model=EventSummaryResponse)
async def event_summary(request: Request) -> EventSummaryResponse:
    zone_ids = [zone.zone_id for zone in request.app.state.zone_service.list_zones()]
    events = request.app.state.event_state_machine.summary(zone_ids=zone_ids)
    return EventSummaryResponse(events=events, count=len(events))


@router.post("/events/observations", response_model=EventSnapshotResponse)
async def submit_observation(
    payload: HandObservationRequest,
    request: Request,
) -> EventSnapshotResponse:
    _ensure_zone_exists(request, payload.zone_id)
    result = request.app.state.event_state_machine.process_observation(
        zone_id=payload.zone_id,
        hand_raised=payload.hand_raised,
        confidence=payload.confidence,
        observed_at=payload.observed_at,
    )
    await _record_and_broadcast_events(request, result.emitted_events)
    return result.snapshot


@router.post(
    "/events/mock-detection",
    response_model=MockDetectionResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def submit_mock_detection(
    payload: MockDetectionRequest,
    request: Request,
) -> MockDetectionResponse:
    return await _run_mock_detection(payload=payload, request=request)


@router.post(
    "/events/mock-sequence",
    response_model=MockSequenceResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def submit_mock_sequence(
    payload: MockSequenceRequest,
    request: Request,
) -> MockSequenceResponse:
    results: list[MockDetectionResponse] = []
    for entry in payload.sequence:
        result = await _run_mock_detection(payload=entry, request=request)
        results.append(result)

    final_active = request.app.state.event_state_machine.active_requests(include_assigned=True)
    final_queue_snapshot = request.app.state.queue_service.snapshot()
    return MockSequenceResponse(
        results=results,
        final_active=final_active,
        final_queue=_queue_preview(final_queue_snapshot),
        count=len(results),
    )


@router.post(
    "/events/{zone_id}/assign",
    response_model=EventSnapshotResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def assign_event(
    zone_id: str,
    payload: AssignEventRequest,
    request: Request,
) -> EventSnapshotResponse:
    _ensure_zone_exists(request, zone_id)
    try:
        result = request.app.state.event_state_machine.assign(
            zone_id=zone_id,
            observed_at=payload.observed_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    await _record_and_broadcast_events(request, result.emitted_events)
    return result.snapshot


@router.post(
    "/events/{zone_id}/served",
    response_model=EventSnapshotResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def mark_served(
    zone_id: str,
    payload: MarkServedRequest,
    request: Request,
) -> EventSnapshotResponse:
    _ensure_zone_exists(request, zone_id)
    try:
        result = request.app.state.event_state_machine.mark_served(
            zone_id=zone_id,
            observed_at=payload.observed_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    await _record_and_broadcast_events(request, result.emitted_events)
    return result.snapshot


@router.post(
    "/events/reset",
    response_model=EventSummaryResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def reset_events(request: Request) -> EventSummaryResponse:
    request.app.state.event_state_machine.reset()
    zone_ids = [zone.zone_id for zone in request.app.state.zone_service.list_zones()]
    events = request.app.state.event_state_machine.summary(zone_ids=zone_ids)
    return EventSummaryResponse(events=events, count=len(events))



def _ensure_zone_exists(request: Request, zone_id: str) -> None:
    if request.app.state.zone_service.get_zone(zone_id) is None:
        raise HTTPException(status_code=404, detail="Zone not found.")


async def _record_and_broadcast_events(
    request: Request,
    raw_events: list[RaiseEventMetadata],
    *,
    persist: bool = True,
    source: str = "state_machine",
) -> None:
    for raw_event in raw_events:
        event = request.app.state.queue_service.apply_event(raw_event)
        if persist:
            request.app.state.storage_service.record_event(event)
        queue_snapshot = request.app.state.queue_service.snapshot()
        await broadcast_event(
            request.app,
            event,
            queue=queue_snapshot,
            source=source,
        )


async def _run_mock_detection(
    payload: MockDetectionRequest,
    request: Request,
) -> MockDetectionResponse:
    zone_service = request.app.state.zone_service

    mode: Literal["zone_id", "point"]
    zone_resolution: Literal["zone_id", "point", "zone_id_precedence"]
    zone_hit: MockDetectionZoneHit
    resolved_zone_id: str | None
    message = ""

    if payload.zone_id is not None:
        mode = "zone_id"
        zone_resolution = "zone_id_precedence" if payload.x is not None and payload.y is not None else "zone_id"
        zone = zone_service.get_zone(payload.zone_id)
        if zone is None:
            zone_hit = MockDetectionZoneHit(hit=False)
            resolved_zone_id = None
            message = "zone_id not found"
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
        mode = "point"
        zone_resolution = "point"
        match = zone_service.point_in_zone(
            payload.x,
            payload.y,
            include_ignore_zones=payload.include_ignore_zones,
        )
        if match.zone is None:
            zone_hit = MockDetectionZoneHit(hit=False)
            resolved_zone_id = None
            message = "no zone hit for given point"
        else:
            zone_hit = MockDetectionZoneHit(
                hit=True,
                zone_id=match.zone.zone_id,
                label=match.zone.label,
                zone_type=match.zone.zone_type,
                multiple_matches=match.multiple_matches,
                matched_zone_ids=match.matched_zone_ids,
            )
            resolved_zone_id = match.zone.zone_id

    queue_before = request.app.state.queue_service.snapshot()
    if not zone_hit.hit or resolved_zone_id is None:
        return MockDetectionResponse(
            accepted=False,
            mode=mode,
            zone_resolution=zone_resolution,
            zone_hit=zone_hit,
            event=None,
            queue=_queue_preview(queue_before),
            message=message or "mock detection not accepted",
        )

    if zone_hit.zone_type == "ignore":
        return MockDetectionResponse(
            accepted=False,
            mode=mode,
            zone_resolution=zone_resolution,
            zone_hit=zone_hit,
            event=None,
            queue=_queue_preview(queue_before),
            message="ignore zone does not generate events",
        )

    result = request.app.state.event_state_machine.process_observation(
        zone_id=resolved_zone_id,
        hand_raised=payload.resolved_hand_raised(),
        confidence=payload.confidence,
        observed_at=payload.observed_at,
    )
    await _record_and_broadcast_events(
        request,
        result.emitted_events,
        persist=False,
        source="mock",
    )
    queue_after = request.app.state.queue_service.snapshot()
    return MockDetectionResponse(
        accepted=True,
        mode=mode,
        zone_resolution=zone_resolution,
        zone_hit=zone_hit,
        event=result.snapshot,
        queue=_queue_preview(queue_after),
        message="mock detection processed",
    )


def _queue_preview(snapshot: QueueSnapshot) -> MockQueuePreview:
    return MockQueuePreview(items=snapshot.items, count=snapshot.count)
