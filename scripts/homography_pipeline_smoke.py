#!/usr/bin/env python3.11
"""Backend homography-aware detection pipeline smoke test (metadata-only)."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from camera_smoke import scan_for_raw_media  # noqa: E402


REQUIRED_MAPPING_FIELDS = (
    "original_x",
    "original_y",
    "scale_mapped_x",
    "scale_mapped_y",
    "mapping_method",
    "homography_enabled",
    "homography_ready",
    "coordinate_mapped",
    "target_width",
    "target_height",
)


class ApiClient(Protocol):
    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        ...

    def post(self, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        ...


@dataclass(frozen=True)
class StepResult:
    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class HomographyPipelineSmokeResult:
    passed: bool
    steps: list[StepResult]


class HttpApiClient:
    def __init__(self, base_url: str, *, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        return self._request("GET", path)

    def post(self, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        return self._request("POST", path, payload)

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        url = f"{self.base_url}{path}"
        data: bytes | None = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
                body = json.loads(raw) if raw.strip() else {}
                return response.status, body
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                body = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                body = {"_raw": raw[:200]}
            return exc.code, body
        except (urllib.error.URLError, OSError) as exc:
            raise ConnectionError(f"Backend unavailable at {url}: {exc}") from exc


def run_homography_pipeline_smoke(
    client: ApiClient,
    *,
    x: float,
    y: float,
) -> HomographyPipelineSmokeResult:
    steps: list[StepResult] = []
    try:
        status, calibration_status = client.get("/calibration/status")
        if _check_response(steps, name="calibration_status", status=status, body=calibration_status):
            _record(
                steps,
                "calibration_status",
                True,
                (
                    "calibration status ok: "
                    f"enabled={calibration_status.get('homography_enabled')} "
                    f"ready={calibration_status.get('homography_ready')}"
                ),
            )

        status, map_point = client.post("/calibration/map-point", {"x": x, "y": y, "method": "auto"})
        if _check_response(steps, name="map_point", status=status, body=map_point):
            _record(
                steps,
                "map_point",
                True,
                (
                    f"map-point method={map_point.get('method')} "
                    f"mapped=({map_point.get('mapped_x')}, {map_point.get('mapped_y')})"
                ),
            )

        status, reset_body = client.post("/events/reset")
        if _check_response(steps, name="events_reset", status=status, body=reset_body):
            _record(steps, "events_reset", True, "events reset ok")

        status, run_once = client.post(
            "/detection/run-once",
            {
                "adapter": "fake",
                "observations": [
                    {
                        "source": "homography_pipeline_smoke",
                        "mode": "point",
                        "x": x,
                        "y": y,
                        "hand_raised": True,
                        "confidence": 0.9,
                        "metadata": {"frame_width": 1920, "frame_height": 1080},
                    }
                ],
            },
        )
        if _check_response(steps, name="run_once", status=status, body=run_once):
            _record(steps, "run_once", True, f"run-once reason={run_once.get('reason')}")
            _validate_mapping_step(steps, calibration_status, run_once)

        status, queue_payload = client.get("/queue")
        if _check_response(steps, name="queue", status=status, body=queue_payload):
            _record(steps, "queue", True, f"queue reachable count={queue_payload.get('count', 0)}")
    except Exception as exc:
        _record(steps, "request_error", False, str(exc))

    return HomographyPipelineSmokeResult(passed=all(step.passed for step in steps), steps=steps)


def _validate_mapping_step(
    steps: list[StepResult],
    calibration_status: dict[str, Any],
    run_once: dict[str, Any],
) -> None:
    results = run_once.get("results", [])
    if not isinstance(results, list) or not results:
        _record(steps, "mapping_metadata", False, "run-once returned no results")
        return
    item = results[0] if isinstance(results[0], dict) else {}
    observation = item.get("observation", {}) if isinstance(item, dict) else {}
    metadata = observation.get("metadata", {}) if isinstance(observation, dict) else {}
    if not isinstance(metadata, dict):
        _record(steps, "mapping_metadata", False, "mapping metadata missing")
        return

    missing = [field for field in REQUIRED_MAPPING_FIELDS if field not in metadata]
    if missing:
        _record(steps, "mapping_metadata", False, f"missing mapping fields: {missing}")
        return

    method = str(metadata.get("mapping_method", ""))
    mismatch = bool(metadata.get("coordinate_space_mismatch", False))
    homography_enabled = bool(calibration_status.get("homography_enabled", False))
    homography_ready = bool(calibration_status.get("homography_ready", False))

    if homography_enabled and homography_ready and not mismatch:
        passed = method == "homography"
        _record(
            steps,
            "mapping_method",
            passed,
            f"mapping_method={method} (expected homography when ready and space-matched)",
        )
        return

    passed = method in {"identity", "scale", "homography"}
    _record(
        steps,
        "mapping_method",
        passed,
        (
            f"controlled mapping_method={method}; "
            f"enabled={homography_enabled} ready={homography_ready} mismatch={mismatch}"
        ),
    )


def _record(steps: list[StepResult], name: str, passed: bool, message: str) -> bool:
    steps.append(StepResult(name=name, passed=passed, message=message))
    return passed


def _check_response(
    steps: list[StepResult],
    *,
    name: str,
    status: int,
    body: dict[str, Any],
    expected_status: int = 200,
) -> bool:
    if status != expected_status:
        return _record(steps, name, False, f"HTTP {status}; expected {expected_status}")
    privacy_issues = scan_for_raw_media(body)
    if privacy_issues:
        return _record(steps, name, False, "; ".join(privacy_issues))
    return True


def print_result(result: HomographyPipelineSmokeResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("HOMOGRAPHY PIPELINE SMOKE PASS" if result.passed else "HOMOGRAPHY PIPELINE SMOKE FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run homography-aware detection pipeline smoke test.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--x", type=float, default=1343.0)
    parser.add_argument("--y", type=float, default=449.0)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_homography_pipeline_smoke(
        HttpApiClient(args.base_url),
        x=float(args.x),
        y=float(args.y),
    )
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
