"""Camera loop endpoints.

These endpoints expose loop metadata only. They never return raw frames and do
not provide frame/snapshot/stream routes.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Depends

from app.models.schemas import (
    CameraLoopConfigureRequest,
    CameraLoopStatusResponse,
    CameraLoopTickResponse,
)
from app.services.dashboard_auth_service import require_dashboard_control_access


router = APIRouter(tags=["loop"])


@router.get("/loop/status", response_model=CameraLoopStatusResponse)
async def loop_status(request: Request) -> CameraLoopStatusResponse:
    return request.app.state.camera_loop_service.get_status()


@router.post(
    "/loop/configure",
    response_model=CameraLoopStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def loop_configure(
    payload: CameraLoopConfigureRequest,
    request: Request,
) -> CameraLoopStatusResponse:
    return request.app.state.camera_loop_service.configure(
        adapter=payload.adapter,
        interval_ms=payload.interval_ms,
        max_iterations=payload.max_iterations,
    )


@router.post(
    "/loop/start",
    response_model=CameraLoopStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def loop_start(request: Request) -> CameraLoopStatusResponse:
    return request.app.state.camera_loop_service.start()


@router.post(
    "/loop/stop",
    response_model=CameraLoopStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def loop_stop(request: Request) -> CameraLoopStatusResponse:
    return request.app.state.camera_loop_service.stop()


@router.post(
    "/loop/tick",
    response_model=CameraLoopTickResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def loop_tick(request: Request) -> CameraLoopTickResponse:
    service = request.app.state.camera_loop_service
    result = await service.run_tick_and_broadcast()
    return CameraLoopTickResponse(status=service.get_status(), result=result)


@router.post(
    "/loop/reset",
    response_model=CameraLoopStatusResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def loop_reset(request: Request) -> CameraLoopStatusResponse:
    return request.app.state.camera_loop_service.reset_stats()

