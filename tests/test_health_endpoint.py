import asyncio
from pathlib import Path

from starlette.requests import Request

from app.api.routes_health import health
from app.services.camera_service import CameraService
from app.services.storage_service import StorageService
from app.services.zone_service import ZoneService


class AppState:
    pass


class AppContext:
    def __init__(self) -> None:
        self.version = "0.1.0"
        self.state = AppState()


def _build_request(app: AppContext) -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/health",
        "headers": [],
        "query_string": b"",
        "app": app,
    }
    return Request(scope)


def test_health_endpoint_returns_expected_payload(tmp_path):
    app = AppContext()
    app.state.camera_service = CameraService(source=0)
    app.state.zone_service = ZoneService.from_file(Path("app/data/zones.example.json"))
    storage = StorageService(tmp_path / "app.db")
    storage.initialize()
    app.state.storage_service = storage

    response = asyncio.run(health(_build_request(app)))

    assert response.status == "ok"
    assert response.privacy_mode == "metadata_only"
    assert response.camera_enabled is False
    assert response.zones_loaded >= 1
    assert response.storage == "ok"

    storage.close()
