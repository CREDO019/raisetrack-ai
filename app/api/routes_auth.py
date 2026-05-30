"""FastAPI routes for dashboard access authorization in Evre 14A/14B."""

from __future__ import annotations

from fastapi import APIRouter, Header, Request, status, HTTPException
from app.models.schemas import DashboardAuthStatusResponse, DashboardAuthVerifyResponse
from app.services.dashboard_auth_service import DashboardAuthService


router = APIRouter(tags=["auth"])


@router.get("/auth/dashboard/status", response_model=DashboardAuthStatusResponse)
async def dashboard_auth_status(request: Request) -> DashboardAuthStatusResponse:
    """Check the status of dashboard authentication."""
    service = _get_auth_service(request)
    enabled = service.is_enabled()
    local_only = service.settings.dashboard_auth_local_only
    
    if not enabled:
        return DashboardAuthStatusResponse(
            enabled=False,
            local_only=local_only,
            token_required=False,
            privacy_mode="metadata_only_no_frame_storage",
            message="Dashboard auth is disabled for local demo."
        )
        
    return DashboardAuthStatusResponse(
        enabled=True,
        local_only=local_only,
        token_required=True,
        privacy_mode="metadata_only_no_frame_storage",
        message="Dashboard token is required."
    )


@router.post("/auth/dashboard/verify", response_model=DashboardAuthVerifyResponse)
async def dashboard_auth_verify(
    request: Request,
    x_raisetrack_dashboard_token: str | None = Header(default=None, alias="X-RaiseTrack-Dashboard-Token"),
) -> DashboardAuthVerifyResponse:
    """Verify the provided dashboard access token."""
    service = _get_auth_service(request)
    client_host = request.client.host if request.client else None
    
    if not service.is_enabled():
        return DashboardAuthVerifyResponse(
            allowed=True,
            reason="auth_ok",
            message="Dashboard erişimi doğrulandı (Auth kapalı)."
        )
        
    if service.settings.dashboard_auth_local_only and not service.is_local_client(client_host):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "allowed": False,
                "reason": "non_local_request",
                "message": "Sadece yerel erişime izin verilir."
            }
        )
        
    if not x_raisetrack_dashboard_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "allowed": False,
                "reason": "token_missing",
                "message": "Dashboard token gerekli."
            }
        )
        
    if not service.validate_token(x_raisetrack_dashboard_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "allowed": False,
                "reason": "token_invalid",
                "message": "Dashboard token hatalı."
            }
        )
        
    return DashboardAuthVerifyResponse(
        allowed=True,
        reason="auth_ok",
        message="Dashboard erişimi doğrulandı."
    )


def _get_auth_service(request: Request) -> DashboardAuthService:
    service = getattr(request.app.state, "dashboard_auth_service", None)
    if isinstance(service, DashboardAuthService):
        return service
    # Fallback to dynamic service using app settings
    settings = getattr(request.app.state, "settings", None)
    if not settings:
        from app.config import get_settings
        settings = get_settings()
    fallback = DashboardAuthService(settings)
    request.app.state.dashboard_auth_service = fallback
    return fallback
