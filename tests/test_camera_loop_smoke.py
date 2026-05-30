from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import camera_loop_smoke  # noqa: E402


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


def _tick(reason: str = "camera_not_running", *, accepted: bool = False, frame_processed: bool = False) -> dict:
    return {
        "status": {
            "running": False,
            "adapter": "fake",
            "interval_ms": 500,
            "tick_count": 1,
            "accepted_count": 1 if accepted else 0,
            "last_reason": "accepted" if accepted else reason,
            "privacy_mode": "metadata_only_no_frame_storage",
        },
        "result": {
            "accepted": accepted,
            "adapter": "fake",
            "frame_processed": frame_processed,
            "observation_count": 1 if accepted else 0,
            "results": [],
            "queue": {"items": [], "count": 0},
            "reason": None if accepted else reason,
            "privacy_mode": "metadata_only_no_frame_storage",
        },
    }


def _responses(*, ticks: int = 3, tick_body: dict | None = None) -> dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]:
    tick_body = tick_body or _tick()
    return {
        ("GET", "/health"): [(200, {"status": "ok"})],
        ("POST", "/loop/reset"): [
            (200, {"running": False, "adapter": "fake", "interval_ms": 500, "tick_count": 0})
        ],
        ("POST", "/loop/configure"): [
            (200, {"running": False, "adapter": "fake", "interval_ms": 500, "tick_count": 0})
        ],
        ("POST", "/loop/tick"): [(200, tick_body) for _ in range(ticks)],
        ("GET", "/loop/status"): [
            (200, {"running": False, "adapter": "fake", "interval_ms": 500, "tick_count": ticks})
        ],
        ("GET", "/queue"): [(200, {"items": [], "count": 0})],
        ("POST", "/loop/stop"): [(200, {"running": False, "adapter": "fake", "interval_ms": 500, "tick_count": ticks})],
    }


def test_cli_parse_defaults() -> None:
    args = camera_loop_smoke.build_parser().parse_args([])
    assert args.base_url == "http://127.0.0.1:8000"
    assert args.adapter == "fake"
    assert args.ticks == 3
    assert args.interval_ms == 500


def test_non_strict_controlled_pass() -> None:
    client = MockApiClient(_responses(ticks=3))
    result = camera_loop_smoke.run_camera_loop_smoke(
        client,
        adapter="fake",
        ticks=3,
        interval_ms=500,
        strict=False,
    )

    assert result.passed is True


def test_strict_behavior_fails_without_processed_tick() -> None:
    client = MockApiClient(_responses(ticks=1, tick_body=_tick("camera_not_running")))
    result = camera_loop_smoke.run_camera_loop_smoke(
        client,
        adapter="fake",
        ticks=1,
        interval_ms=500,
        strict=True,
    )

    assert result.passed is False
    assert any("strict mode" in step.message for step in result.steps)


def test_strict_behavior_passes_with_processed_tick() -> None:
    client = MockApiClient(_responses(ticks=1, tick_body=_tick(accepted=False, frame_processed=True, reason="no_observations")))
    result = camera_loop_smoke.run_camera_loop_smoke(
        client,
        adapter="fake",
        ticks=1,
        interval_ms=500,
        strict=True,
    )

    assert result.passed is True


def test_strict_behavior_accepts_controlled_model_asset_missing() -> None:
    client = MockApiClient(_responses(ticks=1, tick_body=_tick("model_asset_missing")))
    result = camera_loop_smoke.run_camera_loop_smoke(
        client,
        adapter="mediapipe",
        ticks=1,
        interval_ms=500,
        strict=True,
    )

    assert result.passed is True
    assert any("model_asset_missing" in step.message for step in result.steps)


def test_raw_media_scan_fails() -> None:
    client = MockApiClient(_responses(ticks=1, tick_body={"result": {"image": "data:image/png;base64,abc"}}))
    result = camera_loop_smoke.run_camera_loop_smoke(client, adapter="fake", ticks=1, interval_ms=500)

    assert result.passed is False
    assert any("Forbidden raw media field" in step.message for step in result.steps)


def test_endpoint_order_no_raw_endpoints() -> None:
    client = MockApiClient(_responses(ticks=2))
    result = camera_loop_smoke.run_camera_loop_smoke(client, adapter="fake", ticks=2, interval_ms=500)

    assert result.passed is True
    called_paths = [path for _, path, _ in client.calls]
    assert called_paths == [
        "/health",
        "/loop/reset",
        "/loop/configure",
        "/loop/tick",
        "/loop/tick",
        "/loop/status",
        "/queue",
        "/loop/stop",
    ]
    assert "/camera/frame" not in called_paths
    assert "/camera/snapshot" not in called_paths
    assert "/camera/stream" not in called_paths
    assert "/loop/frame" not in called_paths
    assert "/loop/snapshot" not in called_paths
    assert "/loop/stream" not in called_paths
