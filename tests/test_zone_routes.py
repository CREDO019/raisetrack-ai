from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def test_get_zones_returns_wrapper_response():
    with TestClient(create_app()) as client:
        response = client.get("/zones")
        assert response.status_code == 200
        payload = response.json()
        assert payload["venue_id"] == "demo-room-001"
        assert "coordinate_space" in payload
        assert isinstance(payload["zones"], list)
        assert len(payload["zones"]) >= 1


def test_get_zone_by_id_returns_detail():
    with TestClient(create_app()) as client:
        response = client.get("/zones/seat-a1")
        assert response.status_code == 200
        payload = response.json()
        assert payload["zone"]["zone_id"] == "seat-a1"


def test_get_zone_not_found_returns_404():
    with TestClient(create_app()) as client:
        response = client.get("/zones/not-found")
        assert response.status_code == 404


def test_post_zones_hit_test_inside():
    with TestClient(create_app()) as client:
        response = client.post("/zones/hit-test", json={"x": 150, "y": 150})
        assert response.status_code == 200
        payload = response.json()
        assert payload["hit"] is True
        assert payload["zone_id"] == "seat-a1"
        assert payload["zone_type"] == "seat"


def test_post_zones_hit_test_outside():
    with TestClient(create_app()) as client:
        response = client.post("/zones/hit-test", json={"x": 1200, "y": 700})
        assert response.status_code == 200
        payload = response.json()
        assert payload["hit"] is False
        assert payload["zone_id"] is None


def test_post_zones_hit_test_ignore_excluded_by_default():
    with TestClient(create_app()) as client:
        response = client.post("/zones/hit-test", json={"x": 10, "y": 10})
        assert response.status_code == 200
        payload = response.json()
        assert payload["hit"] is False


def test_post_zones_hit_test_ignore_included_when_requested():
    with TestClient(create_app()) as client:
        response = client.post(
            "/zones/hit-test",
            json={"x": 10, "y": 10, "include_ignore_zones": True},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["hit"] is True
        assert payload["zone_type"] == "ignore"


def test_post_zones_reload_success():
    with TestClient(create_app()) as client:
        response = client.post("/zones/reload")
        assert response.status_code == 200
        payload = response.json()
        assert payload["success"] is True
        assert payload["zone_count"] >= 1


def test_post_zones_reload_controlled_error():
    with TestClient(create_app()) as client:
        client.app.state.zone_service._path = Path("/tmp/does-not-exist-zones.json")
        response = client.post("/zones/reload")
        assert response.status_code == 400
        assert "Zone file not found" in response.json()["detail"]
