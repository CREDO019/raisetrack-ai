#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 8C: Local Camera Probe
===========================================

OpenCV ile local kamera source indexlerini memory-only sekilde yoklar.
Goruntu gostermez, dosyaya yazmaz, API endpoint cagirmayaz.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import os
import sys
from typing import Any, Callable, Protocol

from camera_smoke import parse_source


PRIVACY_MODE = "metadata_only_no_frame_storage"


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
class ProbeResult:
    source: int | str
    opened: bool
    read_ok: bool
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    message: str = ""

    @property
    def ready(self) -> bool:
        return self.opened and self.read_ok

    def as_metadata(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "opened": self.opened,
            "read_ok": self.read_ok,
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "message": self.message,
            "privacy_mode": PRIVACY_MODE,
        }


@dataclass(frozen=True)
class ProbeReport:
    results: list[ProbeResult]
    status: str
    strict: bool = False

    @property
    def ready(self) -> bool:
        return self.status == "READY"

    @property
    def exit_code(self) -> int:
        if self.strict and not self.ready:
            return 1
        return 0


def parse_sources(value: str) -> list[int | str]:
    sources = [part.strip() for part in value.split(",") if part.strip()]
    if not sources:
        raise ValueError("At least one source is required.")
    return [parse_source(source) for source in sources]


@contextmanager
def silence_native_stderr():
    """Suppress noisy camera backend warnings without touching stdout."""
    saved_fd = os.dup(2)
    devnull_fd = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull_fd, 2)
        yield
    finally:
        os.dup2(saved_fd, 2)
        os.close(saved_fd)
        os.close(devnull_fd)


def _safe_release(capture: CaptureDevice | None) -> None:
    if capture is None:
        return
    try:
        capture.release()
    except Exception:
        pass


def _prop(capture: CaptureDevice, prop_id: int) -> float | None:
    try:
        value = float(capture.get(prop_id))
    except Exception:
        return None
    return value if value > 0 else None


def _frame_dimensions(frame: Any) -> tuple[int | None, int | None]:
    shape = getattr(frame, "shape", None)
    if isinstance(shape, tuple) and len(shape) >= 2:
        return int(shape[1]), int(shape[0])
    return None, None


def probe_source(
    source: int | str,
    *,
    capture_factory: Callable[[int | str], CaptureDevice] | None = None,
    prop_width: int = 3,
    prop_height: int = 4,
    prop_fps: int = 5,
) -> ProbeResult:
    if capture_factory is None:
        try:
            import cv2
        except ModuleNotFoundError:
            return ProbeResult(
                source=source,
                opened=False,
                read_ok=False,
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
                return ProbeResult(source=source, opened=False, read_ok=False, message="Capture did not open.")

            ok, sample = capture.read()
            read_ok = bool(ok and sample is not None)
            width = int(_prop(capture, prop_width) or 0) or None
            height = int(_prop(capture, prop_height) or 0) or None
            fps = _prop(capture, prop_fps)

            if read_ok and (width is None or height is None):
                frame_width, frame_height = _frame_dimensions(sample)
                width = width or frame_width
                height = height or frame_height

            return ProbeResult(
                source=source,
                opened=True,
                read_ok=read_ok,
                width=width,
                height=height,
                fps=fps,
                message="Camera source opened and sample read succeeded." if read_ok else "Source opened but sample read failed.",
            )
    except Exception as exc:
        return ProbeResult(source=source, opened=False, read_ok=False, message=f"Probe failed safely: {exc}")
    finally:
        _safe_release(capture)


def run_probe(
    sources: list[int | str],
    *,
    strict: bool = False,
    capture_factory: Callable[[int | str], CaptureDevice] | None = None,
) -> ProbeReport:
    results = [probe_source(source, capture_factory=capture_factory) for source in sources]
    status = "READY" if any(result.ready for result in results) else "NO_CAMERA_AVAILABLE"
    return ProbeReport(results=results, status=status, strict=strict)


def print_report(report: ProbeReport) -> None:
    print("RaiseTrack AI - Local Camera Probe")
    print("=" * 42)
    print(f"privacy_mode: {PRIVACY_MODE}")
    print("macOS note: grant camera permission to the terminal/app running Python if sources stay unavailable.")
    for result in report.results:
        metadata = result.as_metadata()
        print(
            "source={source} opened={opened} read_ok={read_ok} width={width} height={height} fps={fps} message={message}".format(
                **metadata
            )
        )
    print(f"LOCAL CAMERA PROBE: {report.status}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Probe local camera source indexes without saving media.")
    parser.add_argument("--sources", default="0,1,2", help="Comma-separated source indexes or URLs")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when no camera source is ready")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        sources = parse_sources(args.sources)
    except ValueError as exc:
        print(f"[FAIL] {exc}")
        return 1
    report = run_probe(sources, strict=bool(args.strict))
    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
