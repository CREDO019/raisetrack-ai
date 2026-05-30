import json

from fastapi.testclient import TestClient

from app.main import create_app


def _assert_no_media_fields(payload: dict) -> None:
    serialized = json.dumps(payload).lower()
    for forbidden in ("frame", "image", "video", "base64"):
        assert forbidden not in serialized


def test_mock_detection_with_zone_id_produces_candidate():
    with TestClient(create_app()) as client:
        response = client.post(
            "/events/mock-detection",
            json={
                "zone_id": "seat-a1",
                "hand_raised": True,
                "confidence": 0.95,
                "observed_at": "2026-05-23T10:00:00Z",
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is True
        assert payload["mode"] == "zone_id"
        assert payload["zone_hit"]["zone_id"] == "seat-a1"
        assert payload["event"]["state"] == "CANDIDATE"
        _assert_no_media_fields(payload)


def test_mock_sequence_with_1_point_6_seconds_becomes_active():
    with TestClient(create_app()) as client:
        client.post("/events/reset")
        response = client.post(
            "/events/mock-sequence",
            json={
                "sequence": [
                    {
                        "zone_id": "seat-a1",
                        "hand_raised": True,
                        "confidence": 0.95,
                        "observed_at": "2026-05-23T10:00:00Z",
                    },
                    {
                        "zone_id": "seat-a1",
                        "hand_raised": True,
                        "confidence": 0.96,
                        "observed_at": "2026-05-23T10:00:01.600Z",
                    },
                ]
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["count"] == 2
        assert payload["results"][0]["event"]["state"] == "CANDIDATE"
        assert payload["results"][1]["event"]["state"] == "ACTIVE_REQUEST"
        assert payload["final_queue"]["count"] == 1
        assert payload["final_queue"]["items"][0]["zone_id"] == "seat-a1"
        _assert_no_media_fields(payload)


def test_mock_detection_with_point_finds_zone_and_processes_event():
    with TestClient(create_app()) as client:
        response = client.post(
            "/events/mock-detection",
            json={
                "x": 150,
                "y": 150,
                "hand_raised": True,
                "confidence": 0.91,
                "observed_at": "2026-05-23T10:00:00Z",
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is True
        assert payload["mode"] == "point"
        assert payload["zone_hit"]["zone_id"] == "seat-a1"
        assert payload["event"]["zone_id"] == "seat-a1"
        _assert_no_media_fields(payload)


def test_mock_detection_ignore_zone_default_returns_no_hit():
    with TestClient(create_app()) as client:
        response = client.post(
            "/events/mock-detection",
            json={
                "x": 10,
                "y": 10,
                "hand_raised": True,
                "confidence": 0.88,
                "observed_at": "2026-05-23T10:00:00Z",
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is False
        assert payload["zone_hit"]["hit"] is False
        assert payload["event"] is None
        _assert_no_media_fields(payload)


def test_mock_detection_outside_point_returns_no_hit_and_no_state_change():
    with TestClient(create_app()) as client:
        client.post("/events/reset")
        response = client.post(
            "/events/mock-detection",
            json={
                "x": 1200,
                "y": 700,
                "hand_raised": True,
                "confidence": 0.88,
                "observed_at": "2026-05-23T10:00:00Z",
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is False
        assert payload["zone_hit"]["hit"] is False
        summary = client.get("/events/summary").json()
        seat_a1 = next(item for item in summary["events"] if item["zone_id"] == "seat-a1")
        assert seat_a1["state"] == "IDLE"


def test_mock_detection_unknown_zone_is_controlled_response():
    with TestClient(create_app()) as client:
        response = client.post(
            "/events/mock-detection",
            json={"zone_id": "unknown-zone", "hand_raised": True},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is False
        assert payload["zone_hit"]["hit"] is False
        assert payload["event"] is None


def test_repeated_active_observation_does_not_increment_raise_count():
    with TestClient(create_app()) as client:
        client.post("/events/reset")
        client.post(
            "/events/mock-sequence",
            json={
                "sequence": [
                    {
                        "zone_id": "seat-a1",
                        "hand_raised": True,
                        "confidence": 0.95,
                        "observed_at": "2026-05-23T10:00:00Z",
                    },
                    {
                        "zone_id": "seat-a1",
                        "hand_raised": True,
                        "confidence": 0.96,
                        "observed_at": "2026-05-23T10:00:01.600Z",
                    },
                ]
            },
        )
        repeated = client.post(
            "/events/mock-detection",
            json={
                "zone_id": "seat-a1",
                "hand_raised": True,
                "confidence": 0.97,
                "observed_at": "2026-05-23T10:00:03.000Z",
            },
        )

        assert repeated.status_code == 200
        payload = repeated.json()
        assert payload["accepted"] is True
        assert payload["event"]["state"] == "ACTIVE_REQUEST"
        assert payload["event"]["raise_count"] == 1


def test_assigned_and_served_keep_queue_consistent():
    with TestClient(create_app()) as client:
        client.post("/events/reset")
        client.post(
            "/events/mock-sequence",
            json={
                "sequence": [
                    {
                        "zone_id": "seat-a1",
                        "hand_raised": True,
                        "confidence": 0.95,
                        "observed_at": "2026-05-23T10:00:00Z",
                    },
                    {
                        "zone_id": "seat-a1",
                        "hand_raised": True,
                        "confidence": 0.96,
                        "observed_at": "2026-05-23T10:00:01.600Z",
                    },
                ]
            },
        )

        assign = client.post("/events/seat-a1/assign", json={})
        queue_after_assign = client.get("/queue").json()
        served = client.post("/events/seat-a1/served", json={})
        queue_after_served = client.get("/queue").json()

        assert assign.status_code == 200
        assert served.status_code == 200
        assert queue_after_assign["count"] == 1
        assert queue_after_assign["items"][0]["state"] == "ASSIGNED"
        assert queue_after_served["count"] == 0
