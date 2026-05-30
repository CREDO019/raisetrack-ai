"""Integration tests for FastAPI dashboard control endpoint protection in Evre 14C/14D."""

from __future__ import annotations

import os
from unittest import mock
import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.dashboard_auth_service import DashboardAuthService


def configure_app_auth(
    client: TestClient,
    enabled: bool = True,
    protect_control: bool = True,
    role_enabled: bool = True,
) -> None:
    """Helper to configure dashboard auth settings on a running test client after lifespan runs."""
    client.app.state.settings = Settings(
        dashboard_auth_enabled=enabled,
        dashboard_auth_token_env="TEST_DASHBOARD_TOKEN",
        dashboard_auth_local_only=True,
        dashboard_auth_protect_control_endpoints=protect_control,
        dashboard_auth_operator_role_enabled=role_enabled,
        dashboard_auth_allowed_roles=("operator",),
    )
    client.app.state.dashboard_auth_service = DashboardAuthService(client.app.state.settings)


def test_control_endpoints_allowed_when_auth_disabled() -> None:
    """Verify control endpoints are fully accessible when auth is disabled."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=False, protect_control=False, role_enabled=False)
        
        # Camera controls
        resp = client.post("/camera/start")
        assert resp.status_code == status.HTTP_200_OK

        # Loop controls
        resp = client.post("/loop/start")
        assert resp.status_code == status.HTTP_200_OK

        # Events controls
        resp = client.post("/events/reset")
        assert resp.status_code == status.HTTP_200_OK


def test_get_status_endpoints_unprotected_when_auth_enabled() -> None:
    """Verify read-only GET status endpoints remain unprotected even when auth is enabled."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        resp = client.get("/camera/status")
        assert resp.status_code == status.HTTP_200_OK

        resp = client.get("/loop/status")
        assert resp.status_code == status.HTTP_200_OK

        resp = client.get("/media-preview/status")
        assert resp.status_code == status.HTTP_200_OK


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_control_endpoints_protected_token_missing() -> None:
    """Verify control endpoints return 401 and token_missing if no token header is provided."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        resp = client.post("/camera/start")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED
        detail = resp.json()["detail"]
        assert detail["allowed"] is False
        assert detail["reason"] == "token_missing"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_control_endpoints_protected_token_invalid() -> None:
    """Verify control endpoints return 401 and token_invalid if provided token is wrong."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        headers = {"X-RaiseTrack-Dashboard-Token": "wrong-pass"}
        resp = client.post("/camera/start", headers=headers)
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED
        detail = resp.json()["detail"]
        assert detail["allowed"] is False
        assert detail["reason"] == "token_invalid"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_control_endpoints_protected_role_missing() -> None:
    """Verify control endpoints return 403 and role_missing if valid token is provided but role header is missing."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        headers = {"X-RaiseTrack-Dashboard-Token": "correct-pass"}
        resp = client.post("/camera/start", headers=headers)
        assert resp.status_code == status.HTTP_403_FORBIDDEN
        detail = resp.json()["detail"]
        assert detail["allowed"] is False
        assert detail["reason"] == "role_missing"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_control_endpoints_protected_role_not_allowed() -> None:
    """Verify control endpoints return 403 and role_not_allowed if valid token but unallowed role is provided."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        headers = {
            "X-RaiseTrack-Dashboard-Token": "correct-pass",
            "X-RaiseTrack-Dashboard-Role": "guest",
        }
        resp = client.post("/camera/start", headers=headers)
        assert resp.status_code == status.HTTP_403_FORBIDDEN
        detail = resp.json()["detail"]
        assert detail["allowed"] is False
        assert detail["reason"] == "role_not_allowed"


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_control_endpoints_allowed_with_correct_token_and_role() -> None:
    """Verify control endpoints allow request (returning 200) with correct token and role."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        headers = {
            "X-RaiseTrack-Dashboard-Token": "correct-pass",
            "X-RaiseTrack-Dashboard-Role": "operator",
        }
        resp = client.post("/camera/start", headers=headers)
        assert resp.status_code == status.HTTP_200_OK


@mock.patch.dict(os.environ, {"TEST_DASHBOARD_TOKEN": "correct-pass"})
def test_control_endpoints_leak_prevention() -> None:
    """Verify no token or role configuration values are leaked in the response payloads or details."""
    app = create_app()
    with TestClient(app) as client:
        configure_app_auth(client, enabled=True, protect_control=True, role_enabled=True)
        
        headers = {
            "X-RaiseTrack-Dashboard-Token": "wrong-pass",
            "X-RaiseTrack-Dashboard-Role": "operator",
        }
        resp = client.post("/camera/start", headers=headers)
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED
        assert "correct-pass" not in resp.text
        assert "wrong-pass" not in resp.text
