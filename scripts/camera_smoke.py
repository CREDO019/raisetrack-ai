#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 8A: Local Camera Smoke Test
================================================

Running backend'e API uzerinden baglanip camera configure/start/status/stop
ve detection/run-once akisini metadata-only sekilde test eder.

Raw frame, snapshot, stream, image, video veya base64 response beklemez.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol


FORBIDDEN_RAW_KEYS: frozenset[str] = frozenset({"frame", "image", "video", "base64", "snapshot", "stream"})
CONTROLLED_DETECTION_REASONS: frozenset[str] = frozenset(
    {
        "camera_not_running",
        "frame_unavailable",
        "adapter_unavailable",
        "model_asset_missing",
        "no_observations",
        "zone_not_found",
        "ignore_zone",
    }
)
RAW_CAMERA_ENDPOINTS: frozenset[str] = frozenset()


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
class CameraSmokeResult:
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


def parse_source(value: str) -> int | str:
    stripped = value.strip()
    if re.fullmatch(r"[+-]?\d+", stripped):
        return int(stripped)
    return stripped


def scan_for_raw_media(payload: Any, *, path: str = "$") -> list[str]:
    issues: list[str] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            key_text = str(key).lower()
            current_path = f"{path}.{key}"
            if key_text in FORBIDDEN_RAW_KEYS:
                issues.append(f"Forbidden raw media field: {current_path}")
            issues.extend(scan_for_raw_media(value, path=current_path))
    elif isinstance(payload, list):
        for index, item in enumerate(payload):
            issues.extend(scan_for_raw_media(item, path=f"{path}[{index}]"))
    elif isinstance(payload, str):
        lowered = payload.strip().lower()
        if lowered.startswith("data:image") or lowered.startswith("data:video"):
            issues.append(f"Forbidden embedded media data URI: {path}")
        elif "base64," in lowered:
            issues.append(f"Forbidden base64-like media payload: {path}")
    return issues


def _record(
    steps: list[StepResult],
    name: str,
    passed: bool,
    message: str,
) -> bool:
    steps.append(StepResult(name=name, passed=passed, message=message))
    return passed


def _check_status_and_privacy(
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


def run_camera_smoke(
    client: ApiClient,
    *,
    source: int | str,
    adapter: str,
    strict: bool = False,
) -> CameraSmokeResult:
    steps: list[StepResult] = []

    try:
        status, body = client.get("/health")
        if _check_status_and_privacy(steps, name="health", status=status, body=body):
            _record(steps, "health", True, "health ok")

        status, body = client.get("/camera/status")
        if _check_status_and_privacy(steps, name="camera_status_initial", status=status, body=body):
            _record(steps, "camera_status_initial", True, str(body.get("status", "unknown")))

        status, body = client.post("/camera/configure", {"source": source})
        if _check_status_and_privacy(steps, name="camera_configure", status=status, body=body):
            configured = body.get("status") in {"configured", "stopped", "unavailable", "error"}
            _record(steps, "camera_configure", configured, "camera configured" if configured else str(body))

        status, body = client.post("/camera/start")
        camera_running = bool(body.get("is_running")) or body.get("status") == "running"
        if _check_status_and_privacy(steps, name="camera_start", status=status, body=body):
            if strict and not camera_running:
                _record(steps, "camera_start", False, f"strict mode requires running camera; got {body.get('status')}")
            else:
                _record(
                    steps,
                    "camera_start",
                    True,
                    f"camera start request completed: {body.get('status', 'unknown')}",
                )

        status, body = client.get("/camera/status")
        if _check_status_and_privacy(steps, name="camera_status_after_start", status=status, body=body):
            camera_running = bool(body.get("is_running")) or body.get("status") == "running"
            _record(steps, "camera_status_after_start", True, str(body.get("status", "unknown")))

        status, body = client.get("/detection/status")
        if _check_status_and_privacy(steps, name="detection_status", status=status, body=body):
            _record(steps, "detection_status", True, "detection status checked")

        status, body = client.post("/detection/run-once", {"adapter": adapter})
        if _check_status_and_privacy(steps, name="detection_run_once", status=status, body=body):
            reason = body.get("reason")
            accepted = bool(body.get("accepted"))
            controlled = reason in CONTROLLED_DETECTION_REASONS
            if strict and reason == "camera_not_running":
                _record(steps, "detection_run_once", False, "strict mode got camera_not_running")
            else:
                _record(
                    steps,
                    "detection_run_once",
                    accepted or controlled,
                    "detection run-once completed"
                    if accepted
                    else f"detection run-once controlled: {reason or 'unknown'}",
                )

        status, body = client.get("/queue")
        if _check_status_and_privacy(steps, name="queue", status=status, body=body):
            _record(steps, "queue", True, "queue reachable")

    except Exception as exc:
        _record(steps, "request_error", False, str(exc))
    finally:
        try:
            status, body = client.post("/camera/stop")
            if _check_status_and_privacy(steps, name="camera_stop", status=status, body=body):
                _record(steps, "camera_stop", True, "camera stopped")
            status, body = client.get("/camera/status")
            if _check_status_and_privacy(steps, name="camera_status_after_stop", status=status, body=body):
                stopped = not bool(body.get("is_running"))
                _record(
                    steps,
                    "camera_status_after_stop",
                    stopped,
                    f"camera status after stop: {body.get('status', 'unknown')}",
                )
        except Exception as exc:
            _record(steps, "camera_stop", False, f"stop/status failed: {exc}")

    return CameraSmokeResult(passed=all(step.passed for step in steps), steps=steps)


def print_result(result: CameraSmokeResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("CAMERA SMOKE PASS" if result.passed else "CAMERA SMOKE FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local camera smoke test through backend APIs.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--source", default="0", help="Camera source: webcam index or RTSP/file URL")
    parser.add_argument("--adapter", choices=("mediapipe", "fake"), default="mediapipe")
    parser.add_argument("--strict", action="store_true", help="Fail if camera does not reach running state")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = HttpApiClient(args.base_url)
    result = run_camera_smoke(
        client,
        source=parse_source(args.source),
        adapter=args.adapter,
        strict=bool(args.strict),
    )
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
