"""Final demo status and report endpoints (Evre 11A/11B/11C)."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.models.schemas import DemoReportResponse, DemoStatusResponse
from app.services.demo_report_service import DemoReportService


router = APIRouter(tags=["demo"])


@router.get("/demo/status", response_model=DemoStatusResponse)
async def demo_status(request: Request) -> DemoStatusResponse:
    service = _get_demo_report_service(request)
    operator_summary = service.build_operator_summary()
    return DemoStatusResponse(
        ready=bool(operator_summary["ready"]),
        queue_count=int(operator_summary["queue_count"]),
        calibration_loaded=bool(operator_summary["calibration_loaded"]),
        homography_ready=bool(operator_summary["homography_ready"]),
        preview_policy=str(operator_summary["preview_policy"]),
        message=str(operator_summary["message"]),
    )


@router.get("/demo/report", response_model=DemoReportResponse)
async def demo_report(request: Request) -> DemoReportResponse:
    service = _get_demo_report_service(request)
    return DemoReportResponse.model_validate(service.build_full_report())


@router.get("/demo/report/markdown")
async def demo_report_markdown(request: Request) -> Response:
    service = _get_demo_report_service(request)
    markdown = service.export_markdown()
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"X-Privacy-Mode": "metadata_only_no_frame_storage"},
    )


def _get_demo_report_service(request: Request) -> DemoReportService:
    service = getattr(request.app.state, "demo_report_service", None)
    if isinstance(service, DemoReportService):
        return service

    fallback = DemoReportService(
        app_version=request.app.version,
        zone_service=request.app.state.zone_service,
        event_state_machine=request.app.state.event_state_machine,
        queue_service=request.app.state.queue_service,
        calibration_service=request.app.state.calibration_service,
        preview_audit_service=request.app.state.preview_audit_service,
        camera_service=request.app.state.camera_service,
        camera_loop_service=request.app.state.camera_loop_service,
        media_policy=request.app.state.media_policy,
    )
    request.app.state.demo_report_service = fallback
    return fallback
