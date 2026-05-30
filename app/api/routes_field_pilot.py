"""FastAPI router for Field Pilot status, report, and summary endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    FieldPilotReportResponse,
    FieldPilotStatusResponse,
    FieldPilotSummaryResponse,
)
from app.services.field_pilot_report_service import FieldPilotReportService

router = APIRouter(prefix="/field-pilot", tags=["field-pilot"])


@router.get("/status", response_model=FieldPilotStatusResponse)
async def get_status() -> FieldPilotStatusResponse:
    """Returns the availability and status of the latest field pilot report."""
    status_data = FieldPilotReportService.latest_report_status()
    return FieldPilotStatusResponse(
        available=status_data["available"],
        decision_level=status_data["decision_level"],
        overall_score=status_data["overall_score"],
        privacy_mode=status_data["privacy_mode"],
        message=status_data["message"],
    )


@router.get("/report", response_model=FieldPilotReportResponse)
async def get_report() -> FieldPilotReportResponse:
    """Returns the parsed and verified pilot report JSON, with a controlled fallback if missing."""
    paths = FieldPilotReportService.get_report_paths()
    loaded_report = None

    for p in paths:
        if p.exists():
            try:
                loaded_report = FieldPilotReportService.load_report(p)
                break
            except Exception:
                continue

    if loaded_report is None:
        return FieldPilotReportResponse(
            report_version="field-pilot-v0.0",
            venue_type="unknown",
            privacy_confirmed=False,
            no_recording_confirmed=False,
            no_identity_tracking_confirmed=False,
            notes=["Saha pilot raporu bulunamadı veya gizlilik doğrulaması eksik."],
            overall_score=0,
            decision="NOT_READY_USE_POSE_OR_YOLO_PLAN",
            warnings=["Saha raporu bulunamadı."],
            next_actions=["Saha doğrulama testlerini tamamlayın ve raporu oluşturun."],
        )

    return FieldPilotReportResponse(**loaded_report)


@router.get("/summary", response_model=FieldPilotSummaryResponse)
async def get_summary() -> FieldPilotSummaryResponse:
    """Returns a summarized metadata overview for the operator dashboard, with controlled fallback."""
    paths = FieldPilotReportService.get_report_paths()
    loaded_report = None

    for p in paths:
        if p.exists():
            try:
                loaded_report = FieldPilotReportService.load_report(p)
                break
            except Exception:
                continue

    if loaded_report is None:
        return FieldPilotSummaryResponse(
            decision_level="NOT_READY_USE_POSE_OR_YOLO_PLAN",
            overall_score=0,
            venue_type="unknown",
            measured_preview_fps=0,
            test_point_count=0,
            ready_points=0,
            partial_points=0,
            not_ready_points=0,
            recommended_next_action="Saha doğrulama testlerini tamamlayın ve raporu oluşturun.",
            privacy_confirmed=False,
            no_recording_confirmed=False,
            no_identity_tracking_confirmed=False,
        )

    summary_data = FieldPilotReportService.build_dashboard_summary(loaded_report)
    return FieldPilotSummaryResponse(**summary_data)
