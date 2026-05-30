from fastapi.testclient import TestClient

from app.main import create_app
from app.services.camera_service import CameraService


class FakeCapture:
    def __init__(self, opened=True, frames=None):
        self._opened = opened
        self._frames = list(frames or [])

    def isOpened(self):
        return self._opened

    def read(self):
        if not self._frames:
            return False, None
        return True, self._frames.pop(0)

    def release(self):
        self._opened = False


def test_get_camera_status():
    with TestClient(create_app()) as client:
        response = client.get("/camera/status")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] in {"not_started", "configured", "stopped"}
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"


def test_post_camera_configure_masks_rtsp_source():
    with TestClient(create_app()) as client:
        response = client.post(
            "/camera/configure",
            json={"source": "rtsp://user:secret@camera.local:554/live/main"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "configured"
        assert payload["source_type"] == "rtsp"
        assert payload["source_display"] == "rtsp://***@camera.local:554/***"
        assert "secret" not in payload["source_display"]


def test_post_camera_start_success_with_mock_capture():
    with TestClient(create_app()) as client:
        client.app.state.camera_service = CameraService(
            source=0,
            capture_factory=lambda source: FakeCapture(opened=True, frames=[object()]),
        )
        client.post("/camera/configure", json={"source": 0})
        response = client.post("/camera/start")

        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "running"
        assert payload["is_running"] is True


def test_post_camera_start_failure_does_not_crash():
    with TestClient(create_app()) as client:
        client.app.state.camera_service = CameraService(
            source=0,
            capture_factory=lambda source: FakeCapture(opened=False),
        )
        client.post("/camera/configure", json={"source": 0})
        response = client.post("/camera/start")

        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] in {"unavailable", "error"}
        assert payload["is_running"] is False

        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"


def test_post_camera_start_rtsp_source_returns_unavailable_without_crash():
    with TestClient(create_app()) as client:
        client.post(
            "/camera/configure",
            json={"source": "rtsp://user:secret@camera.local:554/live/main"},
        )
        response = client.post("/camera/start")

        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "unavailable"
        assert payload["source_type"] == "rtsp"
        assert payload["is_running"] is False


def test_post_camera_stop_idempotent():
    with TestClient(create_app()) as client:
        response1 = client.post("/camera/stop")
        response2 = client.post("/camera/stop")

        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json()["status"] == "stopped"
        assert response2.json()["status"] == "stopped"


def test_raw_frame_endpoints_are_not_exposed():
    with TestClient(create_app()) as client:
        assert client.get("/camera/frame").status_code == 404
        assert client.get("/camera/snapshot").status_code == 404
        assert client.get("/camera/stream").status_code == 404


def test_post_camera_configure_with_performance_fields():
    with TestClient(create_app()) as client:
        response = client.post(
            "/camera/configure",
            json={
                "source": 0,
                "width": 1920,
                "height": 1080,
                "fps": 30,
                "buffer_size": 1,
                "fourcc": "MJPG"
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "configured"
        assert payload["requested_width"] == 1920
        assert payload["requested_height"] == 1080
        assert payload["requested_fps"] == 30
        assert payload["buffer_size"] == 1
        assert payload["fourcc"] == "MJPG"
