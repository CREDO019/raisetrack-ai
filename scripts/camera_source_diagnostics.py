#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 8D: Camera Source Diagnostics
==================================================

OpenCV camera source indexes are probed with metadata-only samples. The script
does not display, save, encode, or return raw frames.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from camera_smoke import parse_source  # noqa: E402
from local_camera_probe import silence_native_stderr  # noqa: E402


PRIVACY_MODE = "metadata_only_no_frame_storage"
DEFAULT_PROP_WIDTH = 3
DEFAULT_PROP_HEIGHT = 4
DEFAULT_PROP_FPS = 5


class CaptureDevice(Protocol):
    def isOpened(self) -> bool:
        ...

    def read(self) -> tuple[bool, Any]:
        ...

    def get(self, prop_id: int) -> float:
        ...

    def release(self) -> None:
        ...


@dataclass(frozen=True)
class SourceDiagnostic:
    source: int | str
    opened: bool
    successful_reads: int
    failed_reads: int
    width: int | None
    height: int | None
    fps: float | None
    backend_name: str | None
    brightness_mean: float | None
    frame_variance: float | None
    first_read_ms: float | None
    average_read_ms: float | None
    suspected_source_type: str
    message: str
    privacy_mode: str = PRIVACY_MODE

    @property
    def ready(self) -> bool:
        return self.opened and self.successful_reads > 0

    def as_metadata(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DiagnosticsReport:
    results: list[SourceDiagnostic]
    status: str
    ready_source: int | str | None
    samples: int
    delay_ms: int
    strict: bool = False
    privacy_mode: str = PRIVACY_MODE

    @property
    def exit_code(self) -> int:
        if self.strict and self.ready_source is None:
            return 1
        return 0

    def as_metadata(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "ready_source": self.ready_source,
            "samples": self.samples,
            "delay_ms": self.delay_ms,
            "strict": self.strict,
            "privacy_mode": self.privacy_mode,
            "results": [result.as_metadata() for result in self.results],
        }


def parse_sources(value: str) -> list[int | str]:
    sources = [part.strip() for part in value.split(",") if part.strip()]
    if not sources:
        raise ValueError("At least one camera source is required.")
    return [parse_source(source) for source in sources]


def _safe_release(capture: CaptureDevice | None) -> None:
    if capture is None:
        return
    try:
        capture.release()
    except Exception:
        pass


def _get_float(capture: CaptureDevice, prop_id: int) -> float | None:
    try:
        value = float(capture.get(prop_id))
    except Exception:
        return None
    return value if value > 0 else None


def _get_backend_name(capture: CaptureDevice) -> str | None:
    getter = getattr(capture, "getBackendName", None)
    if not callable(getter):
        return None
    try:
        name = str(getter())
    except Exception:
        return None
    return name or None


def _frame_dimensions(frame: Any) -> tuple[int | None, int | None]:
    shape = getattr(frame, "shape", None)
    if isinstance(shape, tuple) and len(shape) >= 2:
        return int(shape[1]), int(shape[0])
    return None, None


def _frame_mean(frame: Any) -> float | None:
    mean_fn = getattr(frame, "mean", None)
    if not callable(mean_fn):
        return None
    try:
        return round(float(mean_fn()), 3)
    except Exception:
        return None


def _frame_variance(frame: Any) -> float | None:
    var_fn = getattr(frame, "var", None)
    if not callable(var_fn):
        return None
    try:
        return round(float(var_fn()), 3)
    except Exception:
        return None


def _suspect_source_type(
    *,
    opened: bool,
    successful_reads: int,
    width: int | None,
    height: int | None,
    fps: float | None,
) -> str:
    if not opened or successful_reads <= 0:
        return "unavailable"
    if width and height and width >= 1900 and height >= 1000 and fps and 10 <= fps <= 20:
        return "continuity_camera_possible"
    return "builtin_or_external_unknown"


def diagnose_source(
    source: int | str,
    *,
    samples: int = 5,
    delay_ms: int = 300,
    capture_factory: Callable[[int | str], CaptureDevice] | None = None,
    prop_width: int = DEFAULT_PROP_WIDTH,
    prop_height: int = DEFAULT_PROP_HEIGHT,
    prop_fps: int = DEFAULT_PROP_FPS,
) -> SourceDiagnostic:
    samples = max(1, int(samples))
    delay_ms = max(0, int(delay_ms))
    if capture_factory is None:
        try:
            import cv2
        except ModuleNotFoundError:
            return SourceDiagnostic(
                source=source,
                opened=False,
                successful_reads=0,
                failed_reads=samples,
                width=None,
                height=None,
                fps=None,
                backend_name=None,
                brightness_mean=None,
                frame_variance=None,
                first_read_ms=None,
                average_read_ms=None,
                suspected_source_type="unavailable",
                message="OpenCV is not available in the active environment.",
            )
        capture_factory = cv2.VideoCapture
        prop_width = int(cv2.CAP_PROP_FRAME_WIDTH)
        prop_height = int(cv2.CAP_PROP_FRAME_HEIGHT)
        prop_fps = int(cv2.CAP_PROP_FPS)

    capture: CaptureDevice | None = None
    try:
        with silence_native_stderr():
            capture = capture_factory(source)
            opened = bool(capture is not None and capture.isOpened())
            if not opened:
                return SourceDiagnostic(
                    source=source,
                    opened=False,
                    successful_reads=0,
                    failed_reads=samples,
                    width=None,
                    height=None,
                    fps=None,
                    backend_name=None,
                    brightness_mean=None,
                    frame_variance=None,
                    first_read_ms=None,
                    average_read_ms=None,
                    suspected_source_type="unavailable",
                    message="Capture did not open.",
                )

            successful_reads = 0
            failed_reads = 0
            read_times: list[float] = []
            brightness_values: list[float] = []
            variance_values: list[float] = []
            sample_width: int | None = None
            sample_height: int | None = None

            for index in range(samples):
                started = time.perf_counter()
                ok, sample = capture.read()
                elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
                read_times.append(elapsed_ms)
                if ok and sample is not None:
                    successful_reads += 1
                    width, height = _frame_dimensions(sample)
                    sample_width = sample_width or width
                    sample_height = sample_height or height
                    brightness = _frame_mean(sample)
                    variance = _frame_variance(sample)
                    if brightness is not None:
                        brightness_values.append(brightness)
                    if variance is not None:
                        variance_values.append(variance)
                else:
                    failed_reads += 1

                if index < samples - 1 and delay_ms > 0:
                    time.sleep(delay_ms / 1000)

            prop_width_value = int(_get_float(capture, prop_width) or 0) or None
            prop_height_value = int(_get_float(capture, prop_height) or 0) or None
            fps = _get_float(capture, prop_fps)
            width = prop_width_value or sample_width
            height = prop_height_value or sample_height
            suspected_source_type = _suspect_source_type(
                opened=True,
                successful_reads=successful_reads,
                width=width,
                height=height,
                fps=fps,
            )

            return SourceDiagnostic(
                source=source,
                opened=True,
                successful_reads=successful_reads,
                failed_reads=failed_reads,
                width=width,
                height=height,
                fps=fps,
                backend_name=_get_backend_name(capture),
                brightness_mean=_average(brightness_values),
                frame_variance=_average(variance_values),
                first_read_ms=read_times[0] if read_times else None,
                average_read_ms=_average(read_times),
                suspected_source_type=suspected_source_type,
                message=(
                    "Camera source opened and samples were read."
                    if successful_reads > 0
                    else "Source opened but no sample read succeeded."
                ),
            )
    except Exception as exc:
        return SourceDiagnostic(
            source=source,
            opened=False,
            successful_reads=0,
            failed_reads=samples,
            width=None,
            height=None,
            fps=None,
            backend_name=None,
            brightness_mean=None,
            frame_variance=None,
            first_read_ms=None,
            average_read_ms=None,
            suspected_source_type="unavailable",
            message=f"Diagnostics failed safely: {exc}",
        )
    finally:
        _safe_release(capture)


def _average(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 3)


def run_diagnostics(
    sources: list[int | str],
    *,
    samples: int = 5,
    delay_ms: int = 300,
    strict: bool = False,
    capture_factory: Callable[[int | str], CaptureDevice] | None = None,
) -> DiagnosticsReport:
    results = [
        diagnose_source(
            source,
            samples=samples,
            delay_ms=delay_ms,
            capture_factory=capture_factory,
        )
        for source in sources
    ]
    ready = next((result.source for result in results if result.ready), None)
    status = "READY" if ready is not None else "NO_CAMERA_AVAILABLE"
    return DiagnosticsReport(
        results=results,
        status=status,
        ready_source=ready,
        samples=max(1, int(samples)),
        delay_ms=max(0, int(delay_ms)),
        strict=strict,
    )


def print_report(report: DiagnosticsReport, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(report.as_metadata(), indent=2, sort_keys=True))
        return

    print("RaiseTrack AI - Camera Source Diagnostics")
    print("=" * 48)
    print(f"privacy_mode: {report.privacy_mode}")
    print("note: source type is heuristic; continuity_camera_possible is not a positive identification.")
    for result in report.results:
        print(
            "source={source} opened={opened} successful_reads={successful_reads} failed_reads={failed_reads} "
            "width={width} height={height} fps={fps} backend={backend_name} brightness_mean={brightness_mean} "
            "frame_variance={frame_variance} first_read_ms={first_read_ms} average_read_ms={average_read_ms} "
            "suspected_source_type={suspected_source_type} message={message}".format(**result.as_metadata())
        )
    print("CAMERA SOURCE DIAGNOSTICS COMPLETE")
    if report.ready_source is not None:
        print(f"CAMERA SOURCE READY: {report.ready_source}")
    else:
        print("CAMERA SOURCE READY: none")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Diagnose local OpenCV camera sources without saving media.")
    parser.add_argument("--sources", default="0,1,2,3,4", help="Comma-separated source indexes or URLs")
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--delay-ms", type=int, default=300)
    parser.add_argument("--strict", action="store_true", help="Exit 1 when no source can read samples")
    parser.add_argument("--json", action="store_true", help="Print JSON metadata only")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        sources = parse_sources(args.sources)
    except ValueError as exc:
        print(f"[FAIL] {exc}")
        return 1
    report = run_diagnostics(
        sources,
        samples=args.samples,
        delay_ms=args.delay_ms,
        strict=bool(args.strict),
    )
    print_report(report, json_output=bool(args.json))
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
