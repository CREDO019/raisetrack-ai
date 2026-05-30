#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 8D: MediaPipe Hand Debug
=============================================

Runs the MediaPipe hand adapter on memory-only camera samples and prints
metadata-only diagnostics. No frame is displayed, saved, encoded, or returned.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

_ROOT_DIR = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = Path(__file__).resolve().parent
for path in (_ROOT_DIR, _SCRIPTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from app.services.mediapipe_hand_adapter import MediaPipeHandAdapter  # noqa: E402
from camera_smoke import parse_source  # noqa: E402
from local_camera_probe import silence_native_stderr  # noqa: E402


PRIVACY_MODE = "metadata_only_no_frame_storage"


class CaptureDevice(Protocol):
    def isOpened(self) -> bool:
        ...

    def read(self) -> tuple[bool, Any]:
        ...

    def release(self) -> None:
        ...


@dataclass(frozen=True)
class HandDebugSample:
    sample_index: int
    read_ok: bool
    observation_count: int
    hand_detected: bool
    hand_raised: bool | None
    x: float | None
    y: float | None
    confidence: float | None
    reason: str
    privacy_mode: str = PRIVACY_MODE

    def as_metadata(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class HandDebugReport:
    status: str
    samples: int
    frames_read: int
    observations: int
    hands_detected: int
    raised_count: int
    best_confidence: float | None
    adapter_api: str
    model_asset_status: str
    adapter_message: str
    sample_results: list[HandDebugSample]
    strict: bool = False
    privacy_mode: str = PRIVACY_MODE

    @property
    def exit_code(self) -> int:
        if self.strict and self.status != "HAND_DETECTED":
            return 1
        return 0

    def as_metadata(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "samples": self.samples,
            "frames_read": self.frames_read,
            "observations": self.observations,
            "hands_detected": self.hands_detected,
            "raised_count": self.raised_count,
            "best_confidence": self.best_confidence,
            "adapter_api": self.adapter_api,
            "model_asset_status": self.model_asset_status,
            "adapter_message": self.adapter_message,
            "strict": self.strict,
            "privacy_mode": self.privacy_mode,
            "sample_results": [sample.as_metadata() for sample in self.sample_results],
        }


def _safe_release(capture: CaptureDevice | None) -> None:
    if capture is None:
        return
    try:
        capture.release()
    except Exception:
        pass


def _adapter_unavailable_reason(status: dict[str, Any]) -> str:
    message = str(status.get("message", "")).lower()
    model_asset_status = str(status.get("model_asset_status", ""))
    api = str(status.get("api", "none"))
    if api == "tasks" and model_asset_status in {"not_configured", "not_found"}:
        return "model_asset_missing"
    if api == "tasks" and "model asset" in message and ("not configured" in message or "not found" in message):
        return "model_asset_missing"
    return "adapter_unavailable"


def _final_status(
    *,
    observations: int,
    saw_model_asset_missing: bool,
    saw_adapter_unavailable: bool,
    frames_read: int,
) -> str:
    if observations > 0:
        return "HAND_DETECTED"
    if saw_model_asset_missing:
        return "MODEL_ASSET_MISSING"
    if saw_adapter_unavailable:
        return "ADAPTER_UNAVAILABLE"
    if frames_read <= 0:
        return "NO_FRAME"
    return "NO_HAND_DETECTED"


def run_hand_debug(
    *,
    source: int | str,
    samples: int = 20,
    delay_ms: int = 500,
    model_path: str | None = None,
    strict: bool = False,
    capture_factory: Callable[[int | str], CaptureDevice] | None = None,
    adapter_factory: Callable[[str | None], MediaPipeHandAdapter] | None = None,
) -> HandDebugReport:
    samples = max(1, int(samples))
    delay_ms = max(0, int(delay_ms))
    if adapter_factory is None:
        adapter_factory = lambda configured_model_path: MediaPipeHandAdapter(
            model_asset_path=configured_model_path
        )
    adapter = adapter_factory(model_path)
    adapter_status = adapter.get_status()
    adapter_available = bool(adapter_status.get("available", False))
    adapter_api = str(adapter_status.get("api", "none"))
    model_asset_status = str(adapter_status.get("model_asset_status", "unknown"))
    adapter_message = str(adapter_status.get("message", ""))
    unavailable_reason = _adapter_unavailable_reason(adapter_status)

    if capture_factory is None:
        try:
            import cv2
        except ModuleNotFoundError:
            sample_results = [
                HandDebugSample(
                    sample_index=index,
                    read_ok=False,
                    observation_count=0,
                    hand_detected=False,
                    hand_raised=None,
                    x=None,
                    y=None,
                    confidence=None,
                    reason="no_frame",
                )
                for index in range(samples)
            ]
            return HandDebugReport(
                status="NO_FRAME",
                samples=samples,
                frames_read=0,
                observations=0,
                hands_detected=0,
                raised_count=0,
                best_confidence=None,
                adapter_api=adapter_api,
                model_asset_status=model_asset_status,
                adapter_message="OpenCV is not available in the active environment.",
                sample_results=sample_results,
                strict=strict,
            )
        capture_factory = cv2.VideoCapture

    capture: CaptureDevice | None = None
    sample_results: list[HandDebugSample] = []
    frames_read = 0
    observations_total = 0
    hands_detected = 0
    raised_count = 0
    confidence_values: list[float] = []
    saw_model_asset_missing = unavailable_reason == "model_asset_missing"
    saw_adapter_unavailable = unavailable_reason == "adapter_unavailable" and not adapter_available

    try:
        with silence_native_stderr():
            capture = capture_factory(source)
            opened = bool(capture is not None and capture.isOpened())
            if not opened:
                for index in range(samples):
                    sample_results.append(
                        HandDebugSample(
                            sample_index=index,
                            read_ok=False,
                            observation_count=0,
                            hand_detected=False,
                            hand_raised=None,
                            x=None,
                            y=None,
                            confidence=None,
                            reason="no_frame",
                        )
                    )
                return HandDebugReport(
                    status=_final_status(
                        observations=0,
                        saw_model_asset_missing=saw_model_asset_missing,
                        saw_adapter_unavailable=saw_adapter_unavailable,
                        frames_read=0,
                    ),
                    samples=samples,
                    frames_read=0,
                    observations=0,
                    hands_detected=0,
                    raised_count=0,
                    best_confidence=None,
                    adapter_api=adapter_api,
                    model_asset_status=model_asset_status,
                    adapter_message=adapter_message,
                    sample_results=sample_results,
                    strict=strict,
                )

            for index in range(samples):
                ok, sample = capture.read()
                if not ok or sample is None:
                    sample_results.append(
                        HandDebugSample(
                            sample_index=index,
                            read_ok=False,
                            observation_count=0,
                            hand_detected=False,
                            hand_raised=None,
                            x=None,
                            y=None,
                            confidence=None,
                            reason="no_frame",
                        )
                    )
                elif not adapter_available:
                    frames_read += 1
                    sample_results.append(
                        HandDebugSample(
                            sample_index=index,
                            read_ok=True,
                            observation_count=0,
                            hand_detected=False,
                            hand_raised=None,
                            x=None,
                            y=None,
                            confidence=None,
                            reason=unavailable_reason,
                        )
                    )
                else:
                    frames_read += 1
                    observations = adapter.process_frame(sample)
                    observation_count = len(observations)
                    observations_total += observation_count
                    hand_detected = observation_count > 0
                    if hand_detected:
                        hands_detected += 1
                    first = observations[0] if observations else None
                    hand_raised = first.hand_raised if first is not None else None
                    if hand_raised is True:
                        raised_count += 1
                    confidence = first.confidence if first is not None else None
                    if confidence is not None:
                        confidence_values.append(float(confidence))
                    sample_results.append(
                        HandDebugSample(
                            sample_index=index,
                            read_ok=True,
                            observation_count=observation_count,
                            hand_detected=hand_detected,
                            hand_raised=hand_raised,
                            x=first.x if first is not None else None,
                            y=first.y if first is not None else None,
                            confidence=confidence,
                            reason="hand_detected" if hand_detected else "no_hand_landmarks",
                        )
                    )

                if index < samples - 1 and delay_ms > 0:
                    time.sleep(delay_ms / 1000)
    finally:
        close_fn = getattr(adapter, "close", None)
        if callable(close_fn):
            close_fn()
        _safe_release(capture)

    status = _final_status(
        observations=observations_total,
        saw_model_asset_missing=saw_model_asset_missing,
        saw_adapter_unavailable=saw_adapter_unavailable,
        frames_read=frames_read,
    )
    return HandDebugReport(
        status=status,
        samples=samples,
        frames_read=frames_read,
        observations=observations_total,
        hands_detected=hands_detected,
        raised_count=raised_count,
        best_confidence=round(max(confidence_values), 3) if confidence_values else None,
        adapter_api=adapter_api,
        model_asset_status=model_asset_status,
        adapter_message=adapter_message,
        sample_results=sample_results,
        strict=strict,
    )


def print_report(report: HandDebugReport, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(report.as_metadata(), indent=2, sort_keys=True))
        return

    print("RaiseTrack AI - MediaPipe Hand Debug")
    print("=" * 42)
    print(f"privacy_mode: {report.privacy_mode}")
    print(
        "summary: samples={samples} frames_read={frames_read} observations={observations} "
        "hands_detected={hands_detected} raised_count={raised_count} best_confidence={best_confidence} "
        "adapter_api={adapter_api} model_asset_status={model_asset_status}".format(
            **report.as_metadata()
        )
    )
    print(f"adapter_message: {report.adapter_message}")
    for sample in report.sample_results:
        print(
            "sample={sample_index} read_ok={read_ok} observation_count={observation_count} "
            "hand_detected={hand_detected} hand_raised={hand_raised} x={x} y={y} "
            "confidence={confidence} reason={reason}".format(**sample.as_metadata())
        )
    print(f"HAND DEBUG: {report.status}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run memory-only MediaPipe hand debug samples.")
    parser.add_argument("--source", default="0", help="Camera source index or URL")
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--delay-ms", type=int, default=500)
    parser.add_argument("--model-path", default=None, help="MediaPipe Tasks hand landmarker model path")
    parser.add_argument("--json", action="store_true", help="Print JSON metadata only")
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless at least one hand observation is produced")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = run_hand_debug(
        source=parse_source(args.source),
        samples=args.samples,
        delay_ms=args.delay_ms,
        model_path=args.model_path,
        strict=bool(args.strict),
    )
    print_report(report, json_output=bool(args.json))
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
