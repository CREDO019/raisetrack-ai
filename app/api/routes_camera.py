"""Camera status endpoints.

The API exposes camera state only. It does not stream, persist, or return raw
frames.
"""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Request, Depends

from app.models.schemas import CameraConfigureRequest, CameraStatusResponse
from app.services.dashboard_auth_service import require_dashboard_control_access


router = APIRouter(tags=["camera"])


@router.get("/camera/status", response_model=CameraStatusResponse)
async def camera_status(request: Request) -> CameraStatusResponse:
    status = request.app.state.camera_service.get_status()
    return CameraStatusResponse(**asdict(status))


@router.post(
    "/camera/configure",
    response_model=CameraStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def camera_configure(
    payload: CameraConfigureRequest,
    request: Request,
) -> CameraStatusResponse:
    status = request.app.state.camera_service.configure(
        payload.source,
        requested_width=payload.width,
        requested_height=payload.height,
        requested_fps=payload.fps,
        buffer_size=payload.buffer_size,
        fourcc=payload.fourcc,
    )
    return CameraStatusResponse(**asdict(status))


@router.post(
    "/camera/start",
    response_model=CameraStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def camera_start(request: Request) -> CameraStatusResponse:
    status = request.app.state.camera_service.start()
    return CameraStatusResponse(**asdict(status))


@router.post(
    "/camera/stop",
    response_model=CameraStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def camera_stop(request: Request) -> CameraStatusResponse:
    status = request.app.state.camera_service.stop()
    return CameraStatusResponse(**asdict(status))

