"""Service to manage dashboard access authorization."""

from __future__ import annotations

import os
import secrets
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.config import Settings


class DashboardAuthService:
    """Service to handle dashboard token authentication and client checks."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def is_enabled(self) -> bool:
        """Check if dashboard authentication is enabled."""
        return bool(self.settings.dashboard_auth_enabled)

    def is_local_client(self, client_host: str | None) -> bool:
        """Verify if the request client is on loopback/localhost or testing."""
        if not client_host:
            return False
        host = client_host.strip().lower()
        return host in {"127.0.0.1", "localhost", "::1", "testclient"}

    def validate_token(self, provided_token: str | None) -> bool:
        """Validate the provided token against the configured environment variable in constant time."""
        if not self.is_enabled():
            return True
        if not provided_token:
            return False
        
        env_name = self.settings.dashboard_auth_token_env or "RAISETRACK_DASHBOARD_TOKEN"
        actual_token = os.getenv(env_name, "").strip()
        if not actual_token:
            # If auth is enabled but actual token is not set in env, deny for security (fail closed).
            return False
            
        return secrets.compare_digest(provided_token.strip(), actual_token)

    def can_access_dashboard(self, client_host: str | None, token: str | None) -> bool:
        """Main entry gate for dashboard static / main page access."""
        if not self.is_enabled():
            return True
            
        if self.settings.dashboard_auth_local_only and not self.is_local_client(client_host):
            return False
            
        if not self.settings.dashboard_auth_protect_static:
            return True
            
        return self.validate_token(token)

    def can_access_control_endpoint(self, client_host: str | None, token: str | None) -> bool:
        """Main entry gate for sensitive action endpoints."""
        if not self.is_enabled():
            return True
            
        if self.settings.dashboard_auth_local_only and not self.is_local_client(client_host):
            return False
            
        if not self.settings.dashboard_auth_protect_control_endpoints:
            return True
            
        return self.validate_token(token)

    def is_role_enabled(self) -> bool:
        """Check if role validation is enabled."""
        return bool(self.settings.dashboard_auth_operator_role_enabled)

    def validate_role(self, role: str | None) -> bool:
        """Check if the provided role is in the allowed roles list."""
        if not self.is_role_enabled():
            return True
        if not role:
            return False
        
        allowed_roles = getattr(self.settings, "dashboard_auth_allowed_roles", ("operator",))
        role_cleaned = role.strip().lower()
        return any(role_cleaned == r.strip().lower() for r in allowed_roles)

    def can_call_control_endpoint(
        self, client_host: str | None, token: str | None, role: str | None = None
    ) -> tuple[bool, str]:
        """Verify access credentials for a control endpoint, returning (allowed, reason)."""
        if not self.is_enabled():
            return True, "auth_disabled_allow"

        if self.settings.dashboard_auth_local_only and not self.is_local_client(client_host):
            return False, "non_local_request"

        if not self.settings.dashboard_auth_protect_control_endpoints:
            return True, "auth_disabled_allow"

        if not token:
            return False, "token_missing"

        if not self.validate_token(token):
            return False, "token_invalid"

        if self.is_role_enabled():
            if not role:
                return False, "role_missing"
            if not self.validate_role(role):
                return False, "role_not_allowed"

        return True, "auth_ok"


# ─────────────────────────────────────────────────────────────────────────────
# FastAPI DEPENDENCY
# ─────────────────────────────────────────────────────────────────────────────

from fastapi import Request, Header, HTTPException, status

async def require_dashboard_control_access(
    request: Request,
    x_raisetrack_dashboard_token: str | None = Header(default=None, alias="X-RaiseTrack-Dashboard-Token"),
    x_raisetrack_dashboard_role: str | None = Header(default=None, alias="X-RaiseTrack-Dashboard-Role"),
) -> None:
    """FastAPI dependency to secure control endpoints with metadata-only error responses."""
    service = getattr(request.app.state, "dashboard_auth_service", None)
    if not isinstance(service, DashboardAuthService):
        settings = getattr(request.app.state, "settings", None)
        if not settings:
            from app.config import get_settings
            settings = get_settings()
        service = DashboardAuthService(settings)
        request.app.state.dashboard_auth_service = service

    client_host = request.client.host if request.client else None

    allowed, reason = service.can_call_control_endpoint(
        client_host=client_host,
        token=x_raisetrack_dashboard_token,
        role=x_raisetrack_dashboard_role,
    )

    if allowed:
        return

    if reason == "non_local_request":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "allowed": False,
                "reason": "non_local_request",
                "message": "Sadece yerel erişime izin verilir."
            }
        )
    elif reason == "token_missing":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "allowed": False,
                "reason": "token_missing",
                "message": "Dashboard token gerekli."
            }
        )
    elif reason == "token_invalid":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "allowed": False,
                "reason": "token_invalid",
                "message": "Dashboard token hatalı."
            }
        )
    elif reason == "role_missing":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "allowed": False,
                "reason": "role_missing",
                "message": "Erişim rolü eksik."
            }
        )
    elif reason == "role_not_allowed":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "allowed": False,
                "reason": "role_not_allowed",
                "message": "Bu rol için yetki bulunmuyor."
            }
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "allowed": False,
                "reason": reason,
                "message": "Erişim engellendi."
            }
        )

