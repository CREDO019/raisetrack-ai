from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import camera_smoke  # noqa: E402


class MockApiClient:
    def __init__(self, responses: dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]) -> None:
        self.responses = {key: list(value) for key, value in responses.items()}
        self.calls: list[tuple[str, str, dict[str, Any] | None]] = []

    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        self.calls.append(("GET", path, None))
        return self._pop("GET", path)

    def post(self, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        self.calls.append(("POST", path, payload))
        return self._pop("POST", path)

    def _pop(self, method: str, path: str) -> tuple[int, dict[str, Any]]:
        queue = self.responses.get((method, path))
        if not queue:
            raise AssertionError(f"Unexpected call: {method} {path}")
        return queue.pop(0)


def _base_responses(
    *,
    start_status: dict[str, Any] | None = None,
    detection_body: dict[str, Any] | None = None,
) -> dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]:
    start_status = start_status or {"status": "running", "is_running": True}
    detection_body = detection_body or {
        "accepted": False,
        "adapter": "fake",
        "frame_processed": True,
        "observation_count": 0,
        "results": [],
        "queue": {"items": [], "count": 0},
        "reason": "no_observations",
        "privacy_mode": "metadata_only_no_frame_storage",
    }
    return {
        ("GET", "/health"): [(200, {"status": "ok"})],
        ("GET", "/camera/status"): [
            (200, {"status": "configured", "is_running": False}),
            (200, start_status),
            (200, {"status": "stopped", "is_running": False}),
        ],
        ("POST", "/camera/configure"): [(200, {"status": "configured", "is_running": False})],
        ("POST", "/camera/start"): [(200, start_status)],
        ("GET", "/detection/status"): [
            (
                200,
                {
                    "enabled": False,
                    "adapter": "none",
                    "mode": "interface_only",
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )
        ],
        ("POST", "/detection/run-once"): [(200, detection_body)],
        ("GET", "/queue"): [(200, {"items": [], "count": 0})],
        ("POST", "/camera/stop"): [(200, {"status": "stopped", "is_running": False})],
    }


def test_parse_source_int_and_string() -> None:
    assert camera_smoke.parse_source("0") == 0
    assert camera_smoke.parse_source(" 2 ") == 2
    assert camera_smoke.parse_source("rtsp://example.local/stream") == "rtsp://example.local/stream"


def test_arg_parser_defaults() -> None:
    args = camera_smoke.build_parser().parse_args([])
    assert args.base_url == "http://127.0.0.1:8000"
    assert args.source == "0"
    assert args.adapter == "mediapipe"
    assert args.strict is False


def test_privacy_scan_flags_raw_media_fields() -> None:
    issues = camera_smoke.scan_for_raw_media({"event": {"frame": "raw"}})
    assert issues
    assert "frame" in issues[0]


def test_privacy_scan_allows_metadata_frame_processed() -> None:
    issues = camera_smoke.scan_for_raw_media(
        {
            "frame_processed": True,
            "privacy_mode": "metadata_only_no_frame_storage",
            "message": "Frame processed through detection pipeline.",
        }
    )
    assert issues == []


def test_unavailable_camera_controlled_pass_non_strict() -> None:
    client = MockApiClient(
        _base_responses(
            start_status={"status": "unavailable", "is_running": False},
            detection_body={
                "accepted": False,
                "adapter": "mediapipe",
                "frame_processed": False,
                "observation_count": 0,
                "results": [],
                "queue": {"items": [], "count": 0},
                "reason": "camera_not_running",
            },
        )
    )

    result = camera_smoke.run_camera_smoke(client, source=0, adapter="mediapipe", strict=False)

    assert result.passed is True


def test_adapter_unavailable_controlled_pass() -> None:
    client = MockApiClient(
        _base_responses(
            detection_body={
                "accepted": False,
                "adapter": "mediapipe",
                "frame_processed": False,
                "observation_count": 0,
                "results": [],
                "queue": {"items": [], "count": 0},
                "reason": "adapter_unavailable",
            }
        )
    )

    result = camera_smoke.run_camera_smoke(client, source=0, adapter="mediapipe")

    assert result.passed is True


def test_model_asset_missing_controlled_pass() -> None:
    client = MockApiClient(
        _base_responses(
            detection_body={
                "accepted": False,
                "adapter": "mediapipe",
                "frame_processed": False,
                "observation_count": 0,
                "results": [],
                "queue": {"items": [], "count": 0},
                "reason": "model_asset_missing",
                "message": "MediaPipe Tasks model asset is not configured.",
            }
        )
    )

    result = camera_smoke.run_camera_smoke(client, source=0, adapter="mediapipe", strict=True)

    assert result.passed is True


def test_strict_mode_fails_when_camera_not_running() -> None:
    client = MockApiClient(
        _base_responses(
            start_status={"status": "unavailable", "is_running": False},
            detection_body={
                "accepted": False,
                "adapter": "fake",
                "frame_processed": False,
                "observation_count": 0,
                "results": [],
                "queue": {"items": [], "count": 0},
                "reason": "camera_not_running",
            },
        )
    )

    result = camera_smoke.run_camera_smoke(client, source=0, adapter="fake", strict=True)

    assert result.passed is False
    assert any("strict mode" in step.message for step in result.steps if not step.passed)


def test_endpoint_order_and_no_raw_camera_endpoint_calls() -> None:
    client = MockApiClient(_base_responses())

    result = camera_smoke.run_camera_smoke(client, source=0, adapter="fake")

    assert result.passed is True
    called_paths = [path for _, path, _ in client.calls]
    assert called_paths == [
        "/health",
        "/camera/status",
        "/camera/configure",
        "/camera/start",
        "/camera/status",
        "/detection/status",
        "/detection/run-once",
        "/queue",
        "/camera/stop",
        "/camera/status",
    ]
    assert "/camera/frame" not in called_paths
    assert "/camera/snapshot" not in called_paths
    assert "/camera/stream" not in called_paths


def test_raw_media_response_fails() -> None:
    responses = _base_responses(detection_body={"accepted": True, "image": "data:image/png;base64,abc"})
    client = MockApiClient(responses)

    result = camera_smoke.run_camera_smoke(client, source=0, adapter="fake")

    assert result.passed is False
    assert any("Forbidden raw media field" in step.message for step in result.steps)
