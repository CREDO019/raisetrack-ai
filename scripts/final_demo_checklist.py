#!/usr/bin/env python3.11
"""Final demo readiness checklist for Evre 11A/11B/11C."""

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


RAW_ENDPOINTS = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)


class ApiClient(Protocol):
    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        ...


@dataclass(frozen=True)
class StepResult:
    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class FinalDemoChecklistResult:
    passed: bool
    steps: list[StepResult]


class HttpApiClient:
    def __init__(self, base_url: str, *, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        return self._request("GET", path)

    def _request(self, method: str, path: str) -> tuple[int, dict[str, Any]]:
        url = f"{self.base_url}{path}"
        request = urllib.request.Request(url, method=method, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
                content_type = response.headers.get("Content-Type", "")
                body = json.loads(raw) if raw.strip() and "json" in content_type else {}
                return response.status, body
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                body = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                body = {}
            return exc.code, body
        except (urllib.error.URLError, OSError) as exc:
            raise ConnectionError(f"Backend unavailable at {url}: {exc}") from exc


def run_final_demo_checklist(
    client: ApiClient,
    *,
    strict: bool = False,
) -> FinalDemoChecklistResult:
    steps: list[StepResult] = []
    try:
        status, health = client.get("/health")
        if _check_response(steps, name="health", status=status, body=health):
            privacy = str(health.get("privacy_mode", ""))
            _record(steps, "health", privacy == "metadata_only", "health ok")

        status, _ = client.get("/dashboard/")
        _record(steps, "dashboard", status == 200, f"dashboard http={status}")

        status, zones = client.get("/zones")
        if _check_response(steps, name="zones", status=status, body=zones):
            zone_items = zones.get("zones", zones if isinstance(zones, list) else [])
            _record(steps, "zones", isinstance(zone_items, list), f"zones loaded={len(zone_items)}")

        status, queue = client.get("/queue")
        if _check_response(steps, name="queue", status=status, body=queue):
            _record(steps, "queue", isinstance(queue.get("count", 0), int), "queue reachable")

        status, calibration = client.get("/calibration/status")
        if _check_response(steps, name="calibration_status", status=status, body=calibration):
            loaded = bool(calibration.get("loaded", False))
            ready = bool(calibration.get("homography_ready", False))
            if strict:
                _record(
                    steps,
                    "calibration_strict",
                    loaded and ready,
                    f"strict calibration loaded={loaded} homography_ready={ready}",
                )
            else:
                _record(
                    steps,
                    "calibration_non_strict",
                    True,
                    f"non-strict calibration loaded={loaded} homography_ready={ready}",
                )

        status, homography = client.get("/calibration/homography")
        if _check_response(steps, name="calibration_homography", status=status, body=homography):
            _record(steps, "calibration_homography", True, "calibration/homography reachable")

        status, preview = client.get("/media-preview/status")
        if _check_response(steps, name="media_preview_status", status=status, body=preview):
            privacy_mode = str(preview.get("privacy_mode", ""))
            _record(
                steps,
                "media_preview_privacy",
                privacy_mode == "metadata_only_no_frame_storage",
                f"media preview privacy_mode={privacy_mode}",
            )

        status, demo_status = client.get("/demo/status")
        if _check_response(steps, name="demo_status", status=status, body=demo_status):
            privacy_mode = str(demo_status.get("privacy_mode", ""))
            _record(
                steps,
                "demo_status_privacy",
                privacy_mode == "metadata_only_no_frame_storage",
                f"demo status privacy_mode={privacy_mode}",
            )

        status, demo_report = client.get("/demo/report")
        if _check_response(steps, name="demo_report", status=status, body=demo_report):
            _record(
                steps,
                "demo_report_json",
                isinstance(demo_report.get("generated_at"), str),
                "demo report parseable json",
            )

        raw_ok = True
        for endpoint in RAW_ENDPOINTS:
            status, body = client.get(endpoint)
            endpoint_ok = status == 404 and not scan_for_raw_media(body)
            raw_ok = raw_ok and endpoint_ok
            _record(steps, f"raw_{endpoint}", endpoint_ok, f"{endpoint}: {status}")
        _record(steps, "raw_policy", raw_ok, "raw legacy endpoint policy")
    except Exception as exc:
        _record(steps, "request_error", False, str(exc))

    return FinalDemoChecklistResult(passed=all(step.passed for step in steps), steps=steps)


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
    issues = scan_for_raw_media(body)
    if issues:
        return _record(steps, name, False, "; ".join(issues))
    return True


def print_result(result: FinalDemoChecklistResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("FINAL DEMO CHECKLIST PASS" if result.passed else "FINAL DEMO CHECKLIST FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run final demo readiness checklist.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--strict", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_final_demo_checklist(HttpApiClient(args.base_url), strict=bool(args.strict))
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
