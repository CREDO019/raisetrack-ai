#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 8C: Live Test Checklist
============================================

Canli test oncesi backend, camera, detection, loop, queue ve raw endpoint
kontrollerini metadata-only sekilde calistirir.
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


RAW_ENDPOINTS = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)
CONTROLLED_REASONS = {
    "camera_not_running",
    "frame_unavailable",
    "adapter_unavailable",
    "model_asset_missing",
    "no_observations",
    "zone_not_found",
    "ignore_zone",
}


class ApiClient(Protocol):
    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        ...

    def post(self, path: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        ...


@dataclass(frozen=True)
class ChecklistStep:
    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class ChecklistResult:
    passed: bool
    steps: list[ChecklistStep]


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


def _record(steps: list[ChecklistStep], name: str, passed: bool, message: str) -> bool:
    steps.append(ChecklistStep(name=name, passed=passed, message=message))
    return passed


def _check_json_response(
    steps: list[ChecklistStep],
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


def run_live_test_checklist(
    client: ApiClient,
    *,
    source: int | str,
    strict: bool = False,
) -> ChecklistResult:
    steps: list[ChecklistStep] = []
    camera_running = False
    tick_processed = False

    try:
        status, body = client.get("/health")
        if _check_json_response(steps, name="health", status=status, body=body):
            _record(steps, "health", True, "Sunucu çalışıyor")

        status, body = client.get("/dashboard/")
        if status == 200:
            _record(steps, "dashboard", True, "Dashboard erişilebilir")
        else:
            _record(steps, "dashboard", False, f"Dashboard HTTP {status}")

        status, body = client.get("/camera/status")
        if _check_json_response(steps, name="camera_status_initial", status=status, body=body):
            _record(steps, "camera_status_initial", True, str(body.get("status", "unknown")))

        status, body = client.post("/camera/configure", {"source": source})
        if _check_json_response(steps, name="camera_configure", status=status, body=body):
            _record(steps, "camera_configure", True, f"Kamera yapılandırıldı: {body.get('status')}")

        status, body = client.post("/camera/start")
        if _check_json_response(steps, name="camera_start", status=status, body=body):
            camera_running = bool(body.get("is_running")) or body.get("status") == "running"
            if strict and not camera_running:
                _record(steps, "camera_start", False, f"Sıkı mod kamera çalışıyor durumunu bekler; gelen: {body.get('status')}")
            else:
                _record(steps, "camera_start", True, f"Kamera başlatma isteği tamamlandı: {body.get('status')}")

        status, body = client.get("/camera/status")
        if _check_json_response(steps, name="camera_status_after_start", status=status, body=body):
            camera_running = bool(body.get("is_running")) or body.get("status") == "running"
            _record(steps, "camera_status_after_start", True, str(body.get("status", "unknown")))

        status, body = client.get("/detection/status")
        if _check_json_response(steps, name="detection_status", status=status, body=body):
            _record(steps, "detection_status", True, "Algılama durumu kontrol edildi")

        status, body = client.post(
            "/loop/configure",
            {"adapter": "mediapipe", "interval_ms": 1000, "max_iterations": 3},
        )
        if _check_json_response(steps, name="loop_configure", status=status, body=body):
            _record(steps, "loop_configure", True, "Canlı döngü yapılandırıldı")

        status, body = client.post("/loop/tick")
        if _check_json_response(steps, name="loop_tick", status=status, body=body):
            result = body.get("result", {})
            reason = result.get("reason")
            tick_processed = bool(result.get("frame_processed") or result.get("accepted"))
            controlled = reason in CONTROLLED_REASONS
            if strict and not tick_processed:
                _record(steps, "loop_tick", False, f"Sıkı mod işlenmiş tek adım bekler; gelen: {reason}")
            else:
                _record(
                    steps,
                    "loop_tick",
                    bool(tick_processed or controlled),
                    "Tek döngü adımı çalıştı" if tick_processed else f"Tek döngü adımı kontrollü sonuç verdi: {reason}",
                )

        status, body = client.get("/loop/status")
        if _check_json_response(steps, name="loop_status", status=status, body=body):
            _record(steps, "loop_status", True, f"Canlı döngü adım sayısı: {body.get('tick_count')}")

        status, body = client.get("/queue")
        if _check_json_response(steps, name="queue", status=status, body=body):
            _record(steps, "queue", True, "Söz sırası erişilebilir")

        for endpoint in RAW_ENDPOINTS:
            status, body = client.get(endpoint)
            _record(steps, f"raw_404_{endpoint}", status == 404, f"{endpoint}: {status}")

        if strict and not camera_running:
            _record(steps, "strict_camera", False, "Sıkı mod kamera hazırlığı başarısız")

    except Exception as exc:
        _record(steps, "request_error", False, str(exc))
    finally:
        try:
            status, body = client.post("/loop/stop")
            if _check_json_response(steps, name="loop_stop", status=status, body=body):
                _record(steps, "loop_stop", True, "Canlı döngü durduruldu")
            status, body = client.post("/camera/stop")
            if _check_json_response(steps, name="camera_stop", status=status, body=body):
                _record(steps, "camera_stop", True, "Kamera durduruldu")
        except Exception as exc:
            _record(steps, "stop", False, f"Durdurma adımı başarısız: {exc}")

    return ChecklistResult(passed=all(step.passed for step in steps), steps=steps)


def print_result(result: ChecklistResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("CANLI TEST KONTROL LİSTESİ PASS" if result.passed else "CANLI TEST KONTROL LİSTESİ FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local live-test readiness checklist.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--source", default="0")
    parser.add_argument("--strict", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_live_test_checklist(
        HttpApiClient(args.base_url),
        source=parse_source(args.source),
        strict=bool(args.strict),
    )
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
