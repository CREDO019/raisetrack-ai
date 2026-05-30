from fastapi.testclient import TestClient

from app.main import create_app


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def test_get_detection_status_returns_interface_only():
    with TestClient(create_app()) as client:
        response = client.get("/detection/status")

        assert response.status_code == 200
        payload = response.json()
        assert payload["enabled"] is False
        assert payload["adapter"] == "none"
        assert payload["mode"] == "interface_only"
        assert payload["privacy_mode"] == "metadata_only_no_frame_storage"
        adapter_index = {item["name"]: item for item in payload["available_adapters"]}
        assert "fake" in adapter_index
        assert "mediapipe" in adapter_index
        assert isinstance(adapter_index["mediapipe"]["available"], bool)
        assert adapter_index["mediapipe"]["api"] in {"none", "legacy_solutions", "tasks"}
        assert isinstance(adapter_index["mediapipe"]["message"], str)
        assert "has no attribute 'solutions'" not in adapter_index["mediapipe"]["message"]
        _assert_no_forbidden_keys(payload)


def test_post_detection_fake_run_returns_metadata_only_observations():
    with TestClient(create_app()) as client:
        response = client.post("/detection/fake-run", json={})

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is True
        assert payload["source"] == "fake_adapter"
        assert payload["mode"] == "interface_only"
        assert payload["count"] >= 1
        assert payload["observations"][0]["source"] == "fake_adapter"
        _assert_no_forbidden_keys(payload)


def test_detection_fake_run_does_not_mutate_event_state_machine():
    with TestClient(create_app()) as client:
        before = client.get("/events/summary").json()
        fake_run = client.post("/detection/fake-run", json={})
        after = client.get("/events/summary").json()

        assert fake_run.status_code == 200
        assert before == after


def test_post_detection_run_once_returns_controlled_result_when_camera_not_running():
    with TestClient(create_app()) as client:
        response = client.post("/detection/run-once", json={"adapter": "mediapipe"})

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is False
        assert payload["reason"] == "camera_not_running"
        assert payload["frame_processed"] is False
        assert payload["observation_count"] == 0
        _assert_no_forbidden_keys(payload)


def test_post_detection_run_once_accepts_seed_observation_without_camera():
    with TestClient(create_app()) as client:
        response = client.post(
            "/detection/run-once",
            json={
                "adapter": "fake",
                "observations": [
                    {
                        "source": "pipeline_smoke",
                        "mode": "point",
                        "x": 150,
                        "y": 150,
                        "hand_raised": True,
                        "confidence": 0.9,
                        "metadata": {
                            "frame_width": 1280,
                            "frame_height": 720,
                            "bbox": {
                                "x": 120.0,
                                "y": 110.0,
                                "width": 60.0,
                                "height": 80.0,
                                "x_min": 120.0,
                                "y_min": 110.0,
                                "x_max": 180.0,
                                "y_max": 190.0,
                            },
                        },
                    }
                ],
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["accepted"] is True
        assert payload["reason"] is None
        assert payload["frame_processed"] is True
        assert payload["results"][0]["observation"]["metadata"]["mapping_method"] in {
            "identity",
            "scale",
            "homography",
        }
        overlay = payload["results"][0]["overlay"]
        assert overlay["has_detection"] is True
        assert overlay["type"] == "hand"
        assert overlay["bbox"]["width"] == 60.0
        assert overlay["mapped_center"] == {"x": 150.0, "y": 150.0}
        assert overlay["zone_hit"] is True
        assert overlay["zone_id"] == "seat-a1"
        _assert_no_forbidden_keys(payload)
