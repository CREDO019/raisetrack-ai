"""Integration tests for FastAPI dashboard auth endpoints in Evre 14A/14B."""

from __future__ import annotations

import os
from unittest import mock
import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.dashboard_auth_service import DashboardAuthService


@pytest.fixture
def app_with_auth_disabled() -> FastAPI:
    """FastAPI app with dashboard auth disabled (default state)."""
    # Create clean app instance
    app = create_app()
    app.state.settings = Settings(dashboard_auth_enabled=False)
    app.state.dashboard_auth_service = DashboardAuthService(app.state.settings)
    return app


@pytest.fixture
def app_with_auth_enabled() -> FastAPI:
    """FastAPI app with dashboard auth enabled."""
    app = create_app()
    app.state.settings = Settings(
        dashboard_auth_enabled=True,
        dashboard_auth_token_env="TEST_DASHBOARD_TOKEN",
        dashboard_auth_local_only=True,
    )
    app.state.dashboard_auth_service = DashboardAuthService(app.state.settings)
    return app


def test_auth_status_disabled(app_with_auth_disabled: FastAPI) -> None:
    """Test GET /auth/dashboard/status when auth is disabled."""
    client = TestClient(app_with_auth_disabled)
    resp = client.get("/auth/dashboard/status")
    assert resp.status_code == status.HTTP_200_OK
    
    data = resp.json()
    assert data["enabled"] is False
    assert data["token_required"] is False
    assert data["privacy_mode"] == "metadata_only_no_frame_storage"
    assert "disabled" in data["message"].lower()


def test_auth_status_enabled(app_with_auth_enabled: FastAPI) -> None:
    """Test GET /auth/dashboard/status when auth is enabled."""
    client = TestClient(app_with_auth_enabled)
    resp = client.get("/auth/dashboard/status")
    assert resp.status_code == status.HTTP_200_OK
    
    data = resp.json()
    assert data["enabled"] is True
    assert data["token_required"] is True
    assert data["privacy_mode"] == "metadata_only_no_frame_storage"


def test_auth_verify_disabled(app_with_auth_disabled: FastAPI) -> None:
    """Test POST /auth/dashboard/verify when auth is disabled (always allowed)."""
    client = TestClient(app_with_auth_disabled)
    resp = client.post("/auth/dashboard/verify")
    assert resp.status_code == status.HTTP_200_OK
    
    data = resp.json()
    assert data["allowed"] is True
    assert data["reason"] == "auth_ok"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_auth_verify_enabled_success(app_with_auth_enabled: FastAPI) -> None:
    """Test POST /auth/dashboard/verify with correct header token."""
    client = TestClient(app_with_auth_enabled)
    headers = {"X-RaiseTrack-Dashboard-Token": "correct-pass"}
    resp = client.post("/auth/dashboard/verify", headers=headers)
    assert resp.status_code == status.HTTP_200_OK
    
    data = resp.json()
    assert data["allowed"] is True
    assert data["reason"] == "auth_ok"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_auth_verify_enabled_missing_token(app_with_auth_enabled: FastAPI) -> None:
    """Test POST /auth/dashboard/verify with missing token header."""
    client = TestClient(app_with_auth_enabled)
    resp = client.post("/auth/dashboard/verify")
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED
    
    data = resp.json()
    # FastAPI HTTPException wraps detail as dict
    detail = data["detail"]
    assert detail["allowed"] is False
    assert detail["reason"] == "token_missing"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_auth_verify_enabled_invalid_token(app_with_auth_enabled: FastAPI) -> None:
    """Test POST /auth/dashboard/verify with wrong token."""
    client = TestClient(app_with_auth_enabled)
    headers = {"X-RaiseTrack-Dashboard-Token": "wrong-pass"}
    resp = client.post("/auth/dashboard/verify", headers=headers)
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED
    
    data = resp.json()
    detail = data["detail"]
    assert detail["allowed"] is False
    assert detail["reason"] == "token_invalid"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_auth_verify_enabled_non_local_client(app_with_auth_enabled: FastAPI) -> None:
    """Test POST /auth/dashboard/verify from non-local client is forbidden."""
    client = TestClient(app_with_auth_enabled)
    headers = {"X-RaiseTrack-Dashboard-Token": "correct-pass"}
    
    # We mock request.client to represent a non-local IP
    # TestClient doesn't directly allow setting remote IP in host header, but we can override is_local_client on the service!
    app_with_auth_enabled.state.dashboard_auth_service.is_local_client = lambda host: False
    
    resp = client.post("/auth/dashboard/verify", headers=headers)
    assert resp.status_code == status.HTTP_403_FORBIDDEN
    
    data = resp.json()
    detail = data["detail"]
    assert detail["allowed"] is False
    assert detail["reason"] == "non_local_request"
