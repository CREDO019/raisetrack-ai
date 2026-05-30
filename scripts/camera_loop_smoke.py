#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 8B: Local Camera Loop Smoke Test
=====================================================

Loop endpointlerini metadata-only sekilde test eder. Raw frame/snapshot/stream
endpointlerini cagirmadan loop configure/tick/status/stop akisina bakar.
"""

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

from camera_smoke import parse_source, scan_for_raw_media  # noqa: E402


CONTROLLED_LOOP_REASONS: frozenset[str] = frozenset(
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
class LoopSmokeResult:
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


def _tick_is_controlled_or_ok(tick_body: dict[str, Any]) -> tuple[bool, str]:
    result = tick_body.get("result", {})
    if result.get("accepted") is True:
        return True, "tick accepted"
    reason = result.get("reason")
    if reason in CONTROLLED_LOOP_REASONS:
        return True, f"tick controlled: {reason}"
    return False, f"tick not controlled: {reason or 'unknown'}"


def run_camera_loop_smoke(
    client: ApiClient,
    *,
    adapter: str,
    ticks: int,
    interval_ms: int,
    source: int | str | None = None,
    strict: bool = False,
) -> LoopSmokeResult:
    steps: list[StepResult] = []
    accepted_or_processed_ticks = 0
    model_asset_missing_ticks = 0

    try:
        status, body = client.get("/health")
        if _check_response(steps, name="health", status=status, body=body):
            _record(steps, "health", True, "health ok")

        status, body = client.post("/loop/reset")
        if _check_response(steps, name="loop_reset", status=status, body=body):
            _record(steps, "loop_reset", True, "loop stats reset")

        if source is not None:
            status, body = client.post("/camera/configure", {"source": source})
            if _check_response(steps, name="camera_configure", status=status, body=body):
                _record(steps, "camera_configure", True, f"camera configured: {body.get('status')}")

            status, body = client.post("/camera/start")
            if _check_response(steps, name="camera_start", status=status, body=body):
                running = bool(body.get("is_running")) or body.get("status") == "running"
                if strict and not running:
                    _record(steps, "camera_start", False, f"strict mode requires running camera; got {body.get('status')}")
                else:
                    _record(steps, "camera_start", True, f"camera start request completed: {body.get('status')}")

        status, body = client.post(
            "/loop/configure",
            {"adapter": adapter, "interval_ms": interval_ms, "max_iterations": ticks},
        )
        if _check_response(steps, name="loop_configure", status=status, body=body):
            _record(steps, "loop_configure", True, "loop configured")

        for index in range(ticks):
            status, body = client.post("/loop/tick")
            if not _check_response(steps, name=f"loop_tick_{index + 1}", status=status, body=body):
                continue
            ok, message = _tick_is_controlled_or_ok(body)
            result = body.get("result", {})
            if result.get("accepted") or result.get("frame_processed"):
                accepted_or_processed_ticks += 1
            if result.get("reason") == "model_asset_missing":
                model_asset_missing_ticks += 1
            _record(steps, f"loop_tick_{index + 1}", ok, message)

        status, body = client.get("/loop/status")
        if _check_response(steps, name="loop_status", status=status, body=body):
            _record(steps, "loop_status", True, f"loop ticks: {body.get('tick_count')}")

        status, body = client.get("/queue")
        if _check_response(steps, name="queue", status=status, body=body):
            _record(steps, "queue", True, "queue reachable")

        if strict and accepted_or_processed_ticks <= 0 and model_asset_missing_ticks <= 0:
            _record(steps, "strict", False, "strict mode expected at least one processed or accepted tick")
        elif strict:
            _record(steps, "strict", True, "strict mode completed with processed tick or controlled model asset status")

    except Exception as exc:
        _record(steps, "request_error", False, str(exc))
    finally:
        try:
            status, body = client.post("/loop/stop")
            if _check_response(steps, name="loop_stop", status=status, body=body):
                _record(steps, "loop_stop", True, "loop stopped")
            if source is not None:
                status, body = client.post("/camera/stop")
                if _check_response(steps, name="camera_stop", status=status, body=body):
                    _record(steps, "camera_stop", True, "camera stopped")
        except Exception as exc:
            _record(steps, "stop", False, f"stop failed: {exc}")

    return LoopSmokeResult(passed=all(step.passed for step in steps), steps=steps)


def print_result(result: LoopSmokeResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("CAMERA LOOP SMOKE PASS" if result.passed else "CAMERA LOOP SMOKE FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local camera loop smoke test through backend APIs.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--adapter", choices=("fake", "mediapipe"), default="fake")
    parser.add_argument("--ticks", type=int, default=3)
    parser.add_argument("--interval-ms", type=int, default=500)
    parser.add_argument("--source", default=None, help="Optional camera source to configure/start")
    parser.add_argument("--strict", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    source = parse_source(args.source) if args.source is not None else None
    result = run_camera_loop_smoke(
        HttpApiClient(args.base_url),
        adapter=args.adapter,
        ticks=args.ticks,
        interval_ms=args.interval_ms,
        source=source,
        strict=bool(args.strict),
    )
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
