"""Health endpoint for service and privacy-mode checks."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.models.schemas import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    zone_count = len(request.app.state.zone_service.list_zones())
    storage_ok = request.app.state.storage_service.is_available()
    return HealthResponse(
        status="ok",
        service="RaiseTrack AI",
        version=request.app.version,
        privacy_mode="metadata_only",
        camera_enabled=request.app.state.camera_service.is_running(),
        zones_loaded=zone_count,
        storage="ok" if storage_ok else "unavailable",
    )
