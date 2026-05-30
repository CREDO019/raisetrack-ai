"""Zone endpoints for anonymous seat/area definitions."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from app.models.schemas import (
    ZoneDetailResponse,
    ZoneHitTestRequest,
    ZoneHitTestResponse,
    ZoneListResponse,
    ZoneReloadResponse,
)
from app.services.zone_service import ZoneLoadError


router = APIRouter(tags=["zones"])


@router.get("/zones", response_model=ZoneListResponse)
async def list_zones(
    request: Request,
    include_ignore: bool = Query(default=True),
) -> ZoneListResponse:
    zone_service = request.app.state.zone_service
    return ZoneListResponse(
        venue_id=zone_service.venue_id,
        venue_name=zone_service.venue_name,
        camera_id=zone_service.camera_id,
        coordinate_space=zone_service.coordinate_space,
        zones=zone_service.list_zones(include_ignore=include_ignore),
    )


@router.get("/zones/{zone_id}", response_model=ZoneDetailResponse)
async def get_zone(zone_id: str, request: Request) -> ZoneDetailResponse:
    zone_service = request.app.state.zone_service
    zone = zone_service.get_zone(zone_id)
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found.")
    return ZoneDetailResponse(
        venue_id=zone_service.venue_id,
        venue_name=zone_service.venue_name,
        camera_id=zone_service.camera_id,
        coordinate_space=zone_service.coordinate_space,
        zone=zone,
    )


@router.post("/zones/hit-test", response_model=ZoneHitTestResponse)
async def hit_test_zone(payload: ZoneHitTestRequest, request: Request) -> ZoneHitTestResponse:
    zone_service = request.app.state.zone_service
    match = zone_service.point_in_zone(
        payload.x,
        payload.y,
        include_ignore_zones=payload.include_ignore_zones,
    )
    if match.zone is None:
        return ZoneHitTestResponse(
            x=payload.x,
            y=payload.y,
            hit=False,
            multiple_matches=False,
            matched_zone_ids=[],
        )

    return ZoneHitTestResponse(
        x=payload.x,
        y=payload.y,
        hit=True,
        zone_id=match.zone.zone_id,
        label=match.zone.label,
        zone_type=match.zone.zone_type,
        multiple_matches=match.multiple_matches,
        matched_zone_ids=match.matched_zone_ids,
    )


@router.post("/zones/reload", response_model=ZoneReloadResponse)
async def reload_zones(request: Request) -> ZoneReloadResponse:
    zone_service = request.app.state.zone_service
    try:
        zone_service.reload()
    except ZoneLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return ZoneReloadResponse(
        success=True,
        message="Zone configuration reloaded.",
        zone_count=len(zone_service.list_zones(include_ignore=True)),
    )
