"""Unit tests for DashboardAuthService in Evre 14A/14B."""

from __future__ import annotations

import os
from unittest import mock
import pytest

from app.config import Settings
from app.services.dashboard_auth_service import DashboardAuthService


def test_dashboard_auth_disabled_by_default() -> None:
    """Test that auth is disabled by default and permits all access."""
    settings = Settings(dashboard_auth_enabled=False)
    service = DashboardAuthService(settings)

    assert not service.is_enabled()
    assert service.validate_token("any-token") is True
    assert service.validate_token(None) is True
    assert service.can_access_dashboard("192.168.1.5", "some-token") is True
    assert service.can_access_control_endpoint("192.168.1.5", "some-token") is True


def test_dashboard_auth_is_local_client() -> None:
    """Test client host loopback checks including TestClient support."""
    settings = Settings()
    service = DashboardAuthService(settings)

    assert service.is_local_client("127.0.0.1") is True
    assert service.is_local_client("localhost") is True
    assert service.is_local_client("::1") is True
    assert service.is_local_client("testclient") is True
    assert service.is_local_client("192.168.1.50") is False
    assert service.is_local_client("8.8.8.8") is False
    assert service.is_local_client(None) is False
    assert service.is_local_client("") is False


@mock.patch.dict(os.environ, {"RAISETRACK_DASHBOARD_TOKEN": "secure-moderator-token"})
def test_dashboard_auth_validate_token() -> None:
    """Test token comparison using env variables in constant time."""
    settings = Settings(dashboard_auth_enabled=True, dashboard_auth_token_env="RAISETRACK_DASHBOARD_TOKEN")
    service = DashboardAuthService(settings)

    assert service.is_enabled()
    # Correct token
    assert service.validate_token("secure-moderator-token") is True
    # Incorrect token
    assert service.validate_token("wrong-token") is False
    # None token
    assert service.validate_token(None) is False


@mock.patch.dict(os.environ, {"RAISETRACK_DASHBOARD_TOKEN": "secure-moderator-token"})
def test_dashboard_auth_validate_token_fallback_closed() -> None:
    """Test that if auth is enabled but the env token is missing/empty, it fails closed."""
    # Ensure env token is missing
    if "RAISETRACK_DASHBOARD_TOKEN" in os.environ:
        del os.environ["RAISETRACK_DASHBOARD_TOKEN"]
        
    settings = Settings(dashboard_auth_enabled=True, dashboard_auth_token_env="RAISETRACK_DASHBOARD_TOKEN")
    service = DashboardAuthService(settings)

    assert service.is_enabled()
    assert service.validate_token("secure-moderator-token") is False
    assert service.validate_token("") is False
    assert service.validate_token(None) is False


@mock.patch.dict(os.environ, {"RAISETRACK_DASHBOARD_TOKEN": "secure-moderator-token"})
def test_dashboard_auth_gates_dashboard() -> None:
    """Test access gating for static dashboard pages."""
    settings = Settings(
        dashboard_auth_enabled=True,
        dashboard_auth_token_env="RAISETRACK_DASHBOARD_TOKEN",
        dashboard_auth_local_only=True,
        dashboard_auth_protect_static=True,
    )
    service = DashboardAuthService(settings)

    # 1. Non-local client gets rejected immediately
    assert service.can_access_dashboard("192.168.1.5", "secure-moderator-token") is False

    # 2. Local client with correct token gets allowed
    assert service.can_access_dashboard("127.0.0.1", "secure-moderator-token") is True

    # 3. Local client with incorrect token gets rejected
    assert service.can_access_dashboard("127.0.0.1", "wrong-token") is False


@mock.patch.dict(os.environ, {"RAISETRACK_DASHBOARD_TOKEN": "secure-moderator-token"})
def test_dashboard_auth_gates_endpoints() -> None:
    """Test access gating for control endpoints."""
    settings = Settings(
        dashboard_auth_enabled=True,
        dashboard_auth_token_env="RAISETRACK_DASHBOARD_TOKEN",
        dashboard_auth_local_only=True,
        dashboard_auth_protect_control_endpoints=True,
    )
    service = DashboardAuthService(settings)

    # 1. Non-local client gets rejected
    assert service.can_access_control_endpoint("192.168.1.5", "secure-moderator-token") is False

    # 2. Local client with correct token gets allowed
    assert service.can_access_control_endpoint("127.0.0.1", "secure-moderator-token") is True

    # 3. Local client with incorrect token gets rejected
    assert service.can_access_control_endpoint("127.0.0.1", "wrong-token") is False


@mock.patch.dict(os.environ, {"RAISETRACK_DASHBOARD_TOKEN": "secure-moderator-token"})
def test_dashboard_auth_roles_and_can_call_control_endpoint() -> None:
    """Test role evaluation and granular can_call_control_endpoint reason mapping."""
    settings = Settings(
        dashboard_auth_enabled=True,
        dashboard_auth_token_env="RAISETRACK_DASHBOARD_TOKEN",
        dashboard_auth_local_only=True,
        dashboard_auth_protect_control_endpoints=True,
        dashboard_auth_operator_role_enabled=True,
        dashboard_auth_allowed_roles=("operator", "admin"),
    )
    service = DashboardAuthService(settings)

    # 1. Check basic helper methods
    assert service.is_role_enabled() is True
    assert service.validate_role("operator") is True
    assert service.validate_role("admin") is True
    assert service.validate_role("guest") is False
    assert service.validate_role(None) is False

    # 2. Test can_call_control_endpoint decision paths
    # Non-local client
    allowed, reason = service.can_call_control_endpoint("192.168.1.5", "secure-moderator-token")
    assert allowed is False
    assert reason == "non_local_request"

    # Token missing
    allowed, reason = service.can_call_control_endpoint("127.0.0.1", None)
    assert allowed is False
    assert reason == "token_missing"

    # Token invalid
    allowed, reason = service.can_call_control_endpoint("127.0.0.1", "wrong-token")
    assert allowed is False
    assert reason == "token_invalid"

    # Role missing
    allowed, reason = service.can_call_control_endpoint("127.0.0.1", "secure-moderator-token", role=None)
    assert allowed is False
    assert reason == "role_missing"

    # Role not allowed
    allowed, reason = service.can_call_control_endpoint("127.0.0.1", "secure-moderator-token", role="guest")
    assert allowed is False
    assert reason == "role_not_allowed"

    # Valid and allowed
    allowed, reason = service.can_call_control_endpoint("127.0.0.1", "secure-moderator-token", role="operator")
    assert allowed is True
    assert reason == "auth_ok"

