from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import homography_pipeline_smoke as hps  # noqa: E402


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


def _run_once_payload(mapping_method: str = "homography") -> dict[str, Any]:
    metadata = {
        "original_x": 1343.0,
        "original_y": 449.0,
        "scale_mapped_x": 1343.0,
        "scale_mapped_y": 449.0,
        "homography_mapped_x": 895.3333,
        "homography_mapped_y": 299.3333,
        "mapping_method": mapping_method,
        "homography_enabled": True,
        "homography_ready": True,
        "coordinate_mapped": True,
        "target_width": 1280.0,
        "target_height": 720.0,
        "coordinate_space_mismatch": False,
    }
    return {
        "accepted": True,
        "adapter": "fake",
        "frame_processed": True,
        "observation_count": 1,
        "results": [
            {
                "accepted": True,
                "reason": None,
                "zone_hit": {"hit": True, "zone_id": "seat-a1"},
                "event": None,
                "observation": {
                    "source": "homography_pipeline_smoke",
                    "mode": "point",
                    "x": 1343.0,
                    "y": 449.0,
                    "hand_raised": True,
                    "confidence": 0.9,
                    "metadata": metadata,
                },
            }
        ],
        "queue": {"items": [], "count": 0},
        "reason": None,
        "privacy_mode": "metadata_only_no_frame_storage",
    }


def _responses(
    *,
    homography_enabled: bool = True,
    homography_ready: bool = True,
    mapping_method: str = "homography",
) -> dict[tuple[str, str], list[tuple[int, dict[str, Any]]]]:
    return {
        ("GET", "/calibration/status"): [
            (
                200,
                {
                    "loaded": True,
                    "homography_enabled": homography_enabled,
                    "homography_ready": homography_ready,
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )
        ],
        ("POST", "/calibration/map-point"): [
            (
                200,
                {
                    "method": "homography" if homography_enabled and homography_ready else "identity_placeholder",
                    "mapped_x": 895.3333,
                    "mapped_y": 299.3333,
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )
        ],
        ("POST", "/events/reset"): [(200, {"ok": True, "privacy_mode": "metadata_only_no_frame_storage"})],
        ("POST", "/detection/run-once"): [(200, _run_once_payload(mapping_method=mapping_method))],
        ("GET", "/queue"): [(200, {"items": [], "count": 0})],
    }


def test_parser_defaults() -> None:
    args = hps.build_parser().parse_args([])
    assert args.base_url == "http://127.0.0.1:8000"
    assert args.x == 1343.0
    assert args.y == 449.0


def test_smoke_passes_when_homography_ready_and_used() -> None:
    client = MockApiClient(_responses(homography_enabled=True, homography_ready=True, mapping_method="homography"))
    result = hps.run_homography_pipeline_smoke(client, x=1343, y=449)
    assert result.passed is True


def test_smoke_controlled_pass_when_homography_not_ready() -> None:
    client = MockApiClient(_responses(homography_enabled=True, homography_ready=False, mapping_method="identity"))
    result = hps.run_homography_pipeline_smoke(client, x=1343, y=449)
    assert result.passed is True
    assert any("controlled mapping_method" in step.message for step in result.steps)


def test_smoke_fails_when_required_mapping_metadata_missing() -> None:
    broken = _run_once_payload(mapping_method="homography")
    del broken["results"][0]["observation"]["metadata"]["scale_mapped_x"]
    responses = _responses()
    responses[("POST", "/detection/run-once")] = [(200, broken)]
    client = MockApiClient(responses)
    result = hps.run_homography_pipeline_smoke(client, x=1343, y=449)
    assert result.passed is False
    assert any("missing mapping fields" in step.message for step in result.steps)


def test_smoke_does_not_call_raw_endpoints() -> None:
    client = MockApiClient(_responses())
    result = hps.run_homography_pipeline_smoke(client, x=1343, y=449)
    assert result.passed is True
    called_paths = [path for _, path, _ in client.calls]
    assert called_paths == [
        "/calibration/status",
        "/calibration/map-point",
        "/events/reset",
        "/detection/run-once",
        "/queue",
    ]
    assert "/camera/frame" not in called_paths
    assert "/camera/snapshot" not in called_paths
    assert "/camera/stream" not in called_paths
    assert "/loop/frame" not in called_paths
    assert "/loop/snapshot" not in called_paths
    assert "/loop/stream" not in called_paths
