"""FastAPI entrypoint for the RaiseTrack AI MVP."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes_camera import router as camera_router
from app.api.routes_calibration import router as calibration_router
from app.api.routes_detection import router as detection_router
from app.api.routes_demo import router as demo_router
from app.api.routes_events import router as events_router
from app.api.routes_health import router as health_router
from app.api.routes_loop import router as loop_router
from app.api.routes_media_preview import router as media_preview_router
from app.api.routes_zones import router as zones_router
from app.api.routes_auth import router as auth_router
from app.api.routes_field_pilot import router as field_pilot_router
from app.api.websocket import manager as websocket_manager
from app.api.websocket import router as websocket_router
from app.config import get_settings
from app.services.camera_loop_service import CameraLoopService
from app.services.camera_service import CameraService
from app.services.calibration_service import CalibrationLoadError, CalibrationService
from app.services.demo_report_service import DemoReportService
from app.services.detection_adapter import DetectionObservation
from app.services.detection_pipeline import DetectionPipeline
from app.services.event_state_machine import HandRaiseStateMachine
from app.services.mediapipe_hand_adapter import MediaPipeHandAdapter
from app.services.media_policy import MediaPolicy
from app.services.mock_detection_adapter import FakeDetectionAdapter
from app.services.preview_audit_service import PreviewAuditService
from app.services.preview_session_service import PreviewSessionService
from app.services.queue_service import QueueService
from app.services.storage_service import StorageService
from app.services.zone_service import ZoneService
from app.services.dashboard_auth_service import DashboardAuthService


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.dashboard_auth_service = DashboardAuthService(settings)
    app.state.calibration_service = CalibrationService(
        homography_enabled=settings.homography_enabled,
        homography_max_reprojection_error=settings.homography_max_reprojection_error,
    )
    if settings.calibration_path is not None:
        try:
            app.state.calibration_service.load_from_file(settings.calibration_path)
        except CalibrationLoadError as exc:
            app.state.calibration_service.set_load_error(str(exc))
    app.state.camera_service = CameraService(source=settings.camera_source)
    app.state.media_policy = MediaPolicy(settings)
    app.state.preview_session_service = PreviewSessionService(ttl_seconds=120)
    app.state.preview_audit_service = PreviewAuditService()
    app.state.zone_service = ZoneService.from_file(settings.zones_path)
    app.state.event_state_machine = HandRaiseStateMachine(
        confirmation_seconds=settings.raise_confirmation_seconds,
        cooldown_seconds=settings.event_cooldown_seconds,
    )
    app.state.queue_service = QueueService(state_machine=app.state.event_state_machine)
    app.state.detection_adapter = None
    app.state.fake_detection_adapter = FakeDetectionAdapter(
        seed_observations=[
            DetectionObservation(
                source="fake_adapter",
                mode="zone_id",
                zone_id="seat-a1",
                x=None,
                y=None,
                hand_raised=True,
                confidence=0.9,
                metadata={"preset": "default"},
            )
        ]
    )
    app.state.mediapipe_hand_adapter = MediaPipeHandAdapter()
    app.state.detection_pipeline = DetectionPipeline(
        camera_service=app.state.camera_service,
        zone_service=app.state.zone_service,
        event_state_machine=app.state.event_state_machine,
        queue_service=app.state.queue_service,
        calibration_service=app.state.calibration_service,
        fake_adapter=app.state.fake_detection_adapter,
        mediapipe_adapter=app.state.mediapipe_hand_adapter,
    )
    app.state.camera_loop_service = CameraLoopService(
        detection_pipeline=app.state.detection_pipeline,
        broadcast_callback=websocket_manager.broadcast,
    )
    app.state.demo_report_service = DemoReportService(
        app_version=app.version,
        zone_service=app.state.zone_service,
        event_state_machine=app.state.event_state_machine,
        queue_service=app.state.queue_service,
        calibration_service=app.state.calibration_service,
        preview_audit_service=app.state.preview_audit_service,
        camera_service=app.state.camera_service,
        camera_loop_service=app.state.camera_loop_service,
        media_policy=app.state.media_policy,
    )
    app.state.storage_service = StorageService(settings.database_path)
    app.state.storage_service.initialize()
    yield
    app.state.camera_loop_service.stop()
    app.state.mediapipe_hand_adapter.close()
    app.state.camera_service.stop()
    app.state.storage_service.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="RaiseTrack AI",
        version="0.1.0",
        description="Metadata-only MVP foundation for anonymous hand-raise queue management.",
        lifespan=lifespan,
    )

    app.include_router(health_router)
    app.include_router(calibration_router)
    app.include_router(camera_router)
    app.include_router(detection_router)
    app.include_router(zones_router)
    app.include_router(events_router)
    app.include_router(demo_router)
    app.include_router(loop_router)
    app.include_router(media_preview_router)
    app.include_router(websocket_router)
    app.include_router(auth_router)
    app.include_router(field_pilot_router)

    dashboard_dir = Path(__file__).resolve().parent / "dashboard"
    app.mount("/dashboard", StaticFiles(directory=dashboard_dir, html=True), name="dashboard")
    return app


app = create_app()
