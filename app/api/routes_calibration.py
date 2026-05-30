"""Calibration metadata and homography routes for Evre 10B/10C."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.models.schemas import (
    CalibrationHomographyResponse,
    CalibrationMapPointRequest,
    CalibrationMapPointResponse,
    CalibrationPointsResponse,
    CalibrationStatusResponse,
)
from app.services.calibration_service import CalibrationService


router = APIRouter(tags=["calibration"])


@router.get("/calibration/status", response_model=CalibrationStatusResponse)
async def calibration_status(request: Request) -> CalibrationStatusResponse:
    service = _get_calibration_service(request)
    summary = service.summarize()
    return CalibrationStatusResponse(
        loaded=bool(summary["loaded"]),
        calibration_id=summary["calibration_id"],
        point_count=int(summary["point_count"]),
        homography_enabled=bool(summary["homography_enabled"]),
        homography_ready=bool(summary["homography_ready"]),
        homography_method=summary["homography_method"],
        reprojection_error_mean=summary["reprojection_error_mean"],
        reprojection_error_max=summary["reprojection_error_max"],
        warnings=list(summary.get("warnings", [])),
        privacy_mode="metadata_only_no_frame_storage",
        message=str(summary["message"]),
    )


@router.get("/calibration/points", response_model=CalibrationPointsResponse)
async def calibration_points(request: Request) -> CalibrationPointsResponse:
    service = _get_calibration_service(request)
    points = service.list_points()
    return CalibrationPointsResponse(
        points=points,
        count=len(points),
        privacy_mode="metadata_only_no_frame_storage",
    )


@router.post("/calibration/map-point", response_model=CalibrationMapPointResponse)
async def calibration_map_point(
    payload: CalibrationMapPointRequest,
    request: Request,
) -> CalibrationMapPointResponse:
    service = _get_calibration_service(request)
    mapped = service.map_point(payload.x, payload.y, method=payload.method)
    return CalibrationMapPointResponse(
        x=mapped.x,
        y=mapped.y,
        mapped_x=mapped.mapped_x,
        mapped_y=mapped.mapped_y,
        method=mapped.method,
        homography_enabled=mapped.homography_enabled,
        homography_ready=mapped.homography_ready,
        privacy_mode="metadata_only_no_frame_storage",
    )


@router.get("/calibration/homography", response_model=CalibrationHomographyResponse)
async def calibration_homography(request: Request) -> CalibrationHomographyResponse:
    service = _get_calibration_service(request)
    data = service.homography_metadata()
    return CalibrationHomographyResponse(
        enabled=bool(data["enabled"]),
        ready=bool(data["ready"]),
        method=data["method"],
        matrix=data["matrix"],
        point_count=int(data["point_count"]),
        reprojection_error_mean=data["reprojection_error_mean"],
        reprojection_error_max=data["reprojection_error_max"],
        warnings=list(data.get("warnings", [])),
        privacy_mode="metadata_only_no_frame_storage",
    )


def _get_calibration_service(request: Request) -> CalibrationService:
    service = getattr(request.app.state, "calibration_service", None)
    if isinstance(service, CalibrationService):
        return service
    fallback = CalibrationService()
    request.app.state.calibration_service = fallback
    return fallback
