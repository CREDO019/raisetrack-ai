from fastapi.testclient import TestClient

from app.main import create_app


def _activate_zone(client: TestClient, zone_id: str = "seat-a1") -> None:
    client.post(
        "/events/observations",
        json={
            "zone_id": zone_id,
            "hand_raised": True,
            "confidence": 0.82,
            "observed_at": "2026-05-23T10:00:00Z",
        },
    )
    client.post(
        "/events/observations",
        json={
            "zone_id": zone_id,
            "hand_raised": True,
            "confidence": 0.92,
            "observed_at": "2026-05-23T10:00:01.600000Z",
        },
    )


def test_post_observations_candidate_state():
    with TestClient(create_app()) as client:
        response = client.post(
            "/events/observations",
            json={
                "zone_id": "seat-a1",
                "hand_raised": True,
                "confidence": 0.91,
                "observed_at": "2026-05-23T10:00:00Z",
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["state"] == "CANDIDATE"
        assert payload["raise_count"] == 0


def test_post_observations_active_state():
    with TestClient(create_app()) as client:
        _activate_zone(client, zone_id="seat-a1")

        response = client.get("/events/summary")
        payload = response.json()
        event_by_zone = {item["zone_id"]: item for item in payload["events"]}
        assert event_by_zone["seat-a1"]["state"] == "ACTIVE_REQUEST"
        assert event_by_zone["seat-a1"]["raise_count"] == 1


def test_get_events_active_wrapper():
    with TestClient(create_app()) as client:
        _activate_zone(client, zone_id="seat-a1")

        response = client.get("/events/active")
        assert response.status_code == 200
        payload = response.json()
        assert payload["count"] == 1
        assert payload["active"][0]["zone_id"] == "seat-a1"
        assert payload["active"][0]["state"] == "ACTIVE_REQUEST"


def test_get_events_summary_wrapper():
    with TestClient(create_app()) as client:
        response = client.get("/events/summary")
        assert response.status_code == 200
        payload = response.json()
        assert "events" in payload
        assert payload["count"] == len(payload["events"])
        assert len(payload["events"]) >= 1


def test_assign_endpoint_transitions_to_assigned():
    with TestClient(create_app()) as client:
        _activate_zone(client, zone_id="seat-a1")
        response = client.post("/events/seat-a1/assign", json={})

        assert response.status_code == 200
        payload = response.json()
        assert payload["state"] == "ASSIGNED"
        assert payload["raise_count"] == 1


def test_served_endpoint_transitions_to_served():
    with TestClient(create_app()) as client:
        _activate_zone(client, zone_id="seat-a1")
        client.post("/events/seat-a1/assign", json={})
        response = client.post("/events/seat-a1/served", json={})

        assert response.status_code == 200
        payload = response.json()
        assert payload["state"] == "SERVED"
        assert payload["raise_count"] == 1


def test_reset_endpoint_clears_state_machine():
    with TestClient(create_app()) as client:
        _activate_zone(client, zone_id="seat-a1")
        response = client.post("/events/reset")

        assert response.status_code == 200
        payload = response.json()
        assert payload["count"] == len(payload["events"])
        for event_snapshot in payload["events"]:
            assert event_snapshot["state"] == "IDLE"


def test_invalid_zone_is_rejected():
    with TestClient(create_app()) as client:
        observation = client.post(
            "/events/observations",
            json={"zone_id": "missing-zone", "hand_raised": True},
        )
        assign = client.post("/events/missing-zone/assign", json={})

        assert observation.status_code == 404
        assert assign.status_code == 404


def test_mock_detection_uses_same_processing_logic():
    with TestClient(create_app()) as client:
        first = client.post(
            "/events/mock-detection",
            json={
                "zone_id": "seat-a1",
                "hand_candidate": True,
                "confidence": 0.9,
                "observed_at": "2026-05-23T10:00:00Z",
            },
        )
        second = client.post(
            "/events/mock-detection",
            json={
                "zone_id": "seat-a1",
                "hand_candidate": True,
                "confidence": 0.9,
                "observed_at": "2026-05-23T10:00:01.600000Z",
            },
        )

        assert first.status_code == 200
        assert second.status_code == 200
        assert first.json()["accepted"] is True
        assert second.json()["accepted"] is True
        assert first.json()["event"]["state"] == "CANDIDATE"
        assert second.json()["event"]["state"] == "ACTIVE_REQUEST"
        assert second.json()["queue"]["count"] == 1
