#!/usr/bin/env python3.11
"""Canlı demo öncesi Türkçe, metadata-only operatör checklist'i."""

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


RAW_ENDPOINTS = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)
DEFAULT_HIT_TEST_POINT = {"x": 1343, "y": 449}


class ApiClient(Protocol):
    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        ...

    def post(self, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        ...


@dataclass(frozen=True)
class OperatorStep:
    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class OperatorChecklistResult:
    passed: bool
    steps: list[OperatorStep]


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


def run_operator_checklist(
    client: ApiClient,
    *,
    source: int | str,
    strict: bool = False,
) -> OperatorChecklistResult:
    steps: list[OperatorStep] = []

    try:
        status, body = client.get("/health")
        if _check_response(steps, name="health", status=status, body=body):
            _record(steps, "health", True, "Sunucu çalışıyor")

        status, body = client.get("/dashboard/")
        if status == 200:
            _record(steps, "dashboard", True, "Dashboard erişilebilir")
        else:
            _record(steps, "dashboard", False, f"Dashboard erişilemedi: HTTP {status}")

        status, body = client.get("/zones")
        if _check_response(steps, name="zones", status=status, body=body):
            zones = _extract_zones(body)
            has_live_zone = any(zone.get("zone_id") == "live-test-zone" for zone in zones)
            _record(
                steps,
                "live_zone",
                has_live_zone,
                "Live test zone yüklü" if has_live_zone else "live-test-zone yüklü değil",
            )

        status, body = client.post("/zones/hit-test", DEFAULT_HIT_TEST_POINT)
        if _check_response(steps, name="hit_test", status=status, body=body):
            hit = bool(body.get("hit")) and body.get("zone_id") == "live-test-zone"
            _record(
                steps,
                "hit_test",
                hit,
                "Hit-test başarılı" if hit else f"Hit-test live-test-zone bulamadı: {body.get('zone_id')}",
            )

        status, body = client.get("/detection/status")
        if _check_response(steps, name="detection_status", status=status, body=body):
            adapter = _find_adapter(body, "mediapipe")
            readable = bool(adapter)
            if strict and not bool(adapter.get("available")):
                _record(
                    steps,
                    "detection_status",
                    False,
                    f"Sıkı mod MediaPipe hazır bekler; gelen: {adapter.get('message', 'bilinmiyor')}",
                )
            else:
                _record(
                    steps,
                    "detection_status",
                    readable,
                    "MediaPipe algılama durumu okunabilir" if readable else "MediaPipe adapter bilgisi bulunamadı",
                )

        status, body = client.get("/camera/status")
        if _check_response(steps, name="camera_status", status=status, body=body):
            running = bool(body.get("is_running")) or body.get("status") == "running"
            if strict and not running:
                _record(
                    steps,
                    "camera_status",
                    False,
                    f"Sıkı mod kamera çalışıyor bekler; source={source}, durum={body.get('status')}",
                )
            else:
                _record(steps, "camera_status", True, "Kamera durumu okunabilir")

        status, body = client.get("/queue")
        if _check_response(steps, name="queue", status=status, body=body):
            _record(steps, "queue", True, "Söz sırası erişilebilir")

        raw_ok = True
        for endpoint in RAW_ENDPOINTS:
            status, body = client.get(endpoint)
            if status != 404:
                raw_ok = False
            issues = scan_for_raw_media(body)
            if issues:
                raw_ok = False
                _record(steps, f"raw_privacy_{endpoint}", False, "; ".join(issues))
            else:
                _record(steps, f"raw_404_{endpoint}", status == 404, f"{endpoint}: {status}")
        if raw_ok:
            _record(steps, "raw_endpoints", True, "Raw endpointler yok")

    except Exception as exc:
        _record(steps, "request_error", False, str(exc))

    return OperatorChecklistResult(passed=all(step.passed for step in steps), steps=steps)


def _record(steps: list[OperatorStep], name: str, passed: bool, message: str) -> bool:
    steps.append(OperatorStep(name=name, passed=passed, message=message))
    return passed


def _check_response(
    steps: list[OperatorStep],
    *,
    name: str,
    status: int,
    body: dict[str, Any],
    expected_status: int = 200,
) -> bool:
    if status != expected_status:
        return _record(steps, name, False, f"{name}: HTTP {status}; beklenen {expected_status}")
    issues = scan_for_raw_media(body)
    if issues:
        return _record(steps, name, False, "; ".join(issues))
    return True


def _extract_zones(payload: dict[str, Any]) -> list[dict[str, Any]]:
    zones = payload.get("zones", [])
    if isinstance(zones, list):
        return [zone for zone in zones if isinstance(zone, dict)]
    return []


def _find_adapter(payload: dict[str, Any], name: str) -> dict[str, Any]:
    adapters = payload.get("available_adapters", [])
    if not isinstance(adapters, list):
        return {}
    for adapter in adapters:
        if isinstance(adapter, dict) and adapter.get("name") == name:
            return adapter
    return {}


def print_result(result: OperatorChecklistResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("OPERATÖR CHECKLIST PASS" if result.passed else "OPERATÖR CHECKLIST FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RaiseTrack AI canlı demo operatör checklist'i.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--source", default="0")
    parser.add_argument("--strict", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_operator_checklist(
        HttpApiClient(args.base_url),
        source=parse_source(args.source),
        strict=bool(args.strict),
    )
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
