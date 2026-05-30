from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


FORBIDDEN_KEYS = {"frame", "image", "video", "base64", "snapshot", "stream"}


def _assert_metadata_only(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_metadata_only(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_metadata_only(item)


def test_get_loop_status_200() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/loop/status")

        assert response.status_code == 200
        payload = response.json()
        assert payload["running"] is False
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"
        _assert_metadata_only(payload)


def test_post_loop_configure_200_clamps_interval() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/loop/configure",
            json={"adapter": "fake", "interval_ms": 10, "max_iterations": 3},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["adapter"] == "fake"
        assert payload["interval_ms"] == 100
        assert payload["max_iterations"] == 3
        _assert_metadata_only(payload)


def test_post_loop_tick_200_camera_not_running_controlled() -> None:
    with TestClient(create_app()) as client:
        client.post("/loop/configure", json={"adapter": "fake", "interval_ms": 500})
        response = client.post("/loop/tick")

        assert response.status_code == 200
        payload = response.json()
        assert payload["result"]["accepted"] is False
        assert payload["result"]["reason"] == "camera_not_running"
        assert payload["status"]["tick_count"] == 1
        _assert_metadata_only(payload)


def test_post_loop_start_stop_200() -> None:
    with TestClient(create_app()) as client:
        client.post("/loop/configure", json={"adapter": "fake", "interval_ms": 250, "max_iterations": 1})
        start = client.post("/loop/start")
        stop = client.post("/loop/stop")

        assert start.status_code == 200
        assert stop.status_code == 200
        assert stop.json()["running"] is False


def test_post_loop_reset_200() -> None:
    with TestClient(create_app()) as client:
        client.post("/loop/configure", json={"adapter": "fake", "interval_ms": 500})
        client.post("/loop/tick")
        response = client.post("/loop/reset")

        assert response.status_code == 200
        assert response.json()["tick_count"] == 0


def test_loop_raw_endpoints_absent() -> None:
    with TestClient(create_app()) as client:
        assert client.get("/loop/frame").status_code == 404
        assert client.get("/loop/snapshot").status_code == 404
        assert client.get("/loop/stream").status_code == 404


def test_camera_raw_endpoints_still_absent() -> None:
    with TestClient(create_app()) as client:
        assert client.get("/camera/frame").status_code == 404
        assert client.get("/camera/snapshot").status_code == 404
        assert client.get("/camera/stream").status_code == 404
