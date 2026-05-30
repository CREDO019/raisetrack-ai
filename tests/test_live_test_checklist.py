from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import live_test_checklist as checklist  # noqa: E402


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


def _tick(reason: str = "camera_not_running", *, processed: bool = False) -> dict:
    return {
        "status": {"running": False, "adapter": "mediapipe", "interval_ms": 1000, "tick_count": 1},
        "result": {
            "accepted": False,
            "adapter": "mediapipe",
            "frame_processed": processed,
            "observation_count": 0,
            "results": [],
            "queue": {"items": [], "count": 0},
            "reason": None if processed else reason,
        },
    }


def _responses(*, camera_running: bool = False, tick_body: dict | None = None, raw_status: int = 404):
    camera_status = {"status": "running" if camera_running else "unavailable", "is_running": camera_running}
    responses = {
        ("GET", "/health"): [(200, {"status": "ok"})],
        ("GET", "/dashboard/"): [(200, {})],
        ("GET", "/camera/status"): [(200, {"status": "configured", "is_running": False}), (200, camera_status)],
        ("POST", "/camera/configure"): [(200, {"status": "configured", "is_running": False})],
        ("POST", "/camera/start"): [(200, camera_status)],
        ("GET", "/detection/status"): [(200, {"enabled": False, "adapter": "none"})],
        ("POST", "/loop/configure"): [(200, {"running": False, "adapter": "mediapipe", "interval_ms": 1000})],
        ("POST", "/loop/tick"): [(200, tick_body or _tick())],
        ("GET", "/loop/status"): [(200, {"running": False, "adapter": "mediapipe", "tick_count": 1})],
        ("GET", "/queue"): [(200, {"items": [], "count": 0})],
        ("POST", "/loop/stop"): [(200, {"running": False})],
        ("POST", "/camera/stop"): [(200, {"status": "stopped", "is_running": False})],
    }
    for endpoint in checklist.RAW_ENDPOINTS:
        responses[("GET", endpoint)] = [(raw_status, {})]
    return responses


def test_cli_parse_defaults() -> None:
    args = checklist.build_parser().parse_args([])
    assert args.base_url == "http://127.0.0.1:8000"
    assert args.source == "0"
    assert args.strict is False


def test_non_strict_controlled_pass() -> None:
    client = MockApiClient(_responses())
    result = checklist.run_live_test_checklist(client, source=0, strict=False)

    assert result.passed is True


def test_strict_camera_fail_behavior() -> None:
    client = MockApiClient(_responses(camera_running=False))
    result = checklist.run_live_test_checklist(client, source=0, strict=True)

    assert result.passed is False
    assert any("Sıkı mod" in step.message for step in result.steps)


def test_strict_pass_with_running_camera_and_processed_tick() -> None:
    client = MockApiClient(_responses(camera_running=True, tick_body=_tick(processed=True)))
    result = checklist.run_live_test_checklist(client, source=0, strict=True)

    assert result.passed is True


def test_raw_endpoint_404_required() -> None:
    client = MockApiClient(_responses(raw_status=200))
    result = checklist.run_live_test_checklist(client, source=0, strict=False)

    assert result.passed is False
    assert any("/camera/frame: 200" in step.message for step in result.steps)


def test_response_privacy_scan_fails() -> None:
    responses = _responses()
    responses[("POST", "/loop/tick")] = [(200, {"result": {"image": "data:image/png;base64,abc"}})]
    client = MockApiClient(responses)

    result = checklist.run_live_test_checklist(client, source=0, strict=False)

    assert result.passed is False
    assert any("Forbidden raw media field" in step.message for step in result.steps)


def test_endpoint_order() -> None:
    client = MockApiClient(_responses())
    result = checklist.run_live_test_checklist(client, source=0, strict=False)

    assert result.passed is True
    called = [(method, path) for method, path, _ in client.calls]
    assert called == [
        ("GET", "/health"),
        ("GET", "/dashboard/"),
        ("GET", "/camera/status"),
        ("POST", "/camera/configure"),
        ("POST", "/camera/start"),
        ("GET", "/camera/status"),
        ("GET", "/detection/status"),
        ("POST", "/loop/configure"),
        ("POST", "/loop/tick"),
        ("GET", "/loop/status"),
        ("GET", "/queue"),
        ("GET", "/camera/frame"),
        ("GET", "/camera/snapshot"),
        ("GET", "/camera/stream"),
        ("GET", "/loop/frame"),
        ("GET", "/loop/snapshot"),
        ("GET", "/loop/stream"),
        ("POST", "/loop/stop"),
        ("POST", "/camera/stop"),
    ]


def test_no_forbidden_endpoint_creation_in_backend_routes() -> None:
    route_files = list(Path("app/api").glob("routes_*.py"))
    text = "\n".join(path.read_text(encoding="utf-8") for path in route_files)

    assert '"/camera/frame"' not in text
    assert '"/camera/snapshot"' not in text
    assert '"/camera/stream"' not in text
    assert '"/loop/frame"' not in text
    assert '"/loop/snapshot"' not in text
    assert '"/loop/stream"' not in text
