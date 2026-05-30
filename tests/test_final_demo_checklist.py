from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import final_demo_checklist as fdc  # noqa: E402


class MockApiClient:
    def __init__(self, responses: dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]) -> None:
        self.responses = {key: list(value) for key, value in responses.items()}
        self.calls: list[tuple[str, str, dict[str, Any] | None]] = []

    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        self.calls.append(("GET", path, None))
        return self._pop("GET", path)

    def _pop(self, method: str, path: str) -> tuple[int, dict[str, Any]]:
        queue = self.responses.get((method, path))
        if not queue:
            raise AssertionError(f"Unexpected call: {method} {path}")
        return queue.pop(0)


def _responses(
    *,
    calibration_loaded: bool = True,
    homography_ready: bool = True,
    raw_status: int = 404,
) -> dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]:
    responses = {
        ("GET", "/health"): [(200, {"status": "ok", "privacy_mode": "metadata_only"})],
        ("GET", "/dashboard/"): [(200, {})],
        ("GET", "/zones"): [(200, {"zones": [{"zone_id": "live-test-zone"}]})],
        ("GET", "/queue"): [(200, {"count": 0, "items": []})],
        (
            "GET",
            "/calibration/status",
        ): [
            (
                200,
                {
                    "loaded": calibration_loaded,
                    "homography_ready": homography_ready,
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )
        ],
        ("GET", "/calibration/homography"): [(200, {"enabled": True, "ready": homography_ready})],
        ("GET", "/media-preview/status"): [(200, {"privacy_mode": "metadata_only_no_frame_storage"})],
        (
            "GET",
            "/demo/status",
        ): [
            (
                200,
                {
                    "ready": True,
                    "queue_count": 0,
                    "calibration_loaded": calibration_loaded,
                    "homography_ready": homography_ready,
                    "preview_policy": "controlled_local_only",
                    "privacy_mode": "metadata_only_no_frame_storage",
                    "message": "ok",
                },
            )
        ],
        ("GET", "/demo/report"): [(200, {"generated_at": "2026-05-30T00:00:00+00:00"})],
    }
    for endpoint in fdc.RAW_ENDPOINTS:
        responses[("GET", endpoint)] = [(raw_status, {})]
    return responses


def test_parser_defaults() -> None:
    args = fdc.build_parser().parse_args([])
    assert args.base_url == "http://127.0.0.1:8000"
    assert args.strict is False


def test_non_strict_pass_with_homography_not_ready() -> None:
    client = MockApiClient(_responses(calibration_loaded=False, homography_ready=False))
    result = fdc.run_final_demo_checklist(client, strict=False)
    assert result.passed is True
    assert any("non-strict calibration" in step.message for step in result.steps)


def test_strict_fails_when_homography_not_ready() -> None:
    client = MockApiClient(_responses(calibration_loaded=True, homography_ready=False))
    result = fdc.run_final_demo_checklist(client, strict=True)
    assert result.passed is False
    assert any("strict calibration" in step.message for step in result.steps)


def test_raw_endpoint_404_required() -> None:
    client = MockApiClient(_responses(raw_status=200))
    result = fdc.run_final_demo_checklist(client, strict=False)
    assert result.passed is False
    assert any("/camera/frame: 200" in step.message for step in result.steps)


def test_endpoint_order() -> None:
    client = MockApiClient(_responses())
    result = fdc.run_final_demo_checklist(client, strict=False)
    assert result.passed is True
    called_paths = [path for _, path, _ in client.calls]
    assert called_paths == [
        "/health",
        "/dashboard/",
        "/zones",
        "/queue",
        "/calibration/status",
        "/calibration/homography",
        "/media-preview/status",
        "/demo/status",
        "/demo/report",
        "/camera/frame",
        "/camera/snapshot",
        "/camera/stream",
        "/loop/frame",
        "/loop/snapshot",
        "/loop/stream",
    ]
