from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import operator_checklist  # noqa: E402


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


def _responses(
    *,
    live_zone: bool = True,
    hit: bool = True,
    camera_running: bool = False,
    mediapipe_available: bool = True,
    raw_status: int = 404,
) -> dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]:
    zones = [{"zone_id": "live-test-zone", "label": "Live Test Zone"}] if live_zone else []
    zone_id = "live-test-zone" if hit else None
    responses = {
        ("GET", "/health"): [(200, {"status": "ok"})],
        ("GET", "/dashboard/"): [(200, {})],
        ("GET", "/zones"): [(200, {"zones": zones})],
        ("POST", "/zones/hit-test"): [(200, {"hit": hit, "zone_id": zone_id})],
        (
            "GET",
            "/detection/status",
        ): [
            (
                200,
                {
                    "available_adapters": [
                        {
                            "name": "fake",
                            "available": True,
                            "message": "Fake adapter ready.",
                        },
                        {
                            "name": "mediapipe",
                            "available": mediapipe_available,
                            "message": "MediaPipe ready." if mediapipe_available else "Model dosyası eksik.",
                        },
                    ],
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )
        ],
        ("GET", "/camera/status"): [
            (200, {"status": "running" if camera_running else "configured", "is_running": camera_running})
        ],
        ("GET", "/queue"): [(200, {"items": [], "count": 0})],
    }
    for endpoint in operator_checklist.RAW_ENDPOINTS:
        responses[("GET", endpoint)] = [(raw_status, {})]
    return responses


def test_cli_parse_defaults() -> None:
    args = operator_checklist.build_parser().parse_args([])
    assert args.base_url == "http://127.0.0.1:8000"
    assert args.source == "0"
    assert args.strict is False


def test_non_strict_operator_checklist_pass() -> None:
    client = MockApiClient(_responses(camera_running=False, mediapipe_available=False))
    result = operator_checklist.run_operator_checklist(client, source=0, strict=False)

    assert result.passed is True


def test_live_test_zone_missing_controlled_fail() -> None:
    client = MockApiClient(_responses(live_zone=False))
    result = operator_checklist.run_operator_checklist(client, source=0)

    assert result.passed is False
    assert any("live-test-zone yüklü değil" in step.message for step in result.steps)


def test_hit_test_false_controlled_fail() -> None:
    client = MockApiClient(_responses(hit=False))
    result = operator_checklist.run_operator_checklist(client, source=0)

    assert result.passed is False
    assert any("Hit-test live-test-zone bulamadı" in step.message for step in result.steps)


def test_raw_endpoints_must_be_404() -> None:
    client = MockApiClient(_responses(raw_status=200))
    result = operator_checklist.run_operator_checklist(client, source=0)

    assert result.passed is False
    assert any("/camera/frame: 200" in step.message for step in result.steps)


def test_strict_requires_running_camera() -> None:
    client = MockApiClient(_responses(camera_running=False, mediapipe_available=True))
    result = operator_checklist.run_operator_checklist(client, source=0, strict=True)

    assert result.passed is False
    assert any("Sıkı mod kamera" in step.message for step in result.steps)


def test_strict_requires_available_mediapipe() -> None:
    client = MockApiClient(_responses(camera_running=True, mediapipe_available=False))
    result = operator_checklist.run_operator_checklist(client, source=0, strict=True)

    assert result.passed is False
    assert any("Sıkı mod MediaPipe" in step.message for step in result.steps)


def test_strict_passes_when_camera_and_mediapipe_ready() -> None:
    client = MockApiClient(_responses(camera_running=True, mediapipe_available=True))
    result = operator_checklist.run_operator_checklist(client, source=0, strict=True)

    assert result.passed is True


def test_response_privacy_scan_fails() -> None:
    responses = _responses()
    responses[("GET", "/queue")] = [(200, {"image": "data:image/png;base64,abc"})]
    client = MockApiClient(responses)

    result = operator_checklist.run_operator_checklist(client, source=0)

    assert result.passed is False
    assert any("Forbidden raw media field" in step.message for step in result.steps)


def test_endpoint_order() -> None:
    client = MockApiClient(_responses())
    result = operator_checklist.run_operator_checklist(client, source=0)

    assert result.passed is True
    called = [(method, path) for method, path, _ in client.calls]
    assert called == [
        ("GET", "/health"),
        ("GET", "/dashboard/"),
        ("GET", "/zones"),
        ("POST", "/zones/hit-test"),
        ("GET", "/detection/status"),
        ("GET", "/camera/status"),
        ("GET", "/queue"),
        ("GET", "/camera/frame"),
        ("GET", "/camera/snapshot"),
        ("GET", "/camera/stream"),
        ("GET", "/loop/frame"),
        ("GET", "/loop/snapshot"),
        ("GET", "/loop/stream"),
    ]


def test_print_result_uses_turkish_messages(capsys) -> None:
    result = operator_checklist.run_operator_checklist(MockApiClient(_responses()), source=0)

    operator_checklist.print_result(result)

    output = capsys.readouterr().out
    assert "Sunucu çalışıyor" in output
    assert "Dashboard erişilebilir" in output
    assert "OPERATÖR CHECKLIST PASS" in output
