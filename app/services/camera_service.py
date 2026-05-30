"""Phase-1 camera service.

This service supports controlled camera start/stop operations for webcam or
RTSP-like sources. It never writes frames, photos, or videos to disk.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
import sys
from typing import Any, Callable, Literal, Protocol
from urllib.parse import urlsplit


CameraSource = int | str
CameraStatus = Literal[
    "not_started",
    "configured",
    "starting",
    "running",
    "unavailable",
    "stopped",
    "error",
]
CameraSourceType = Literal["webcam", "rtsp", "file", "unknown"]
PRIVACY_MODE = "metadata_only_no_frame_storage"


class CaptureDevice(Protocol):
    def isOpened(self) -> bool:
        ...

    def read(self) -> tuple[bool, Any]:
        ...

    def release(self) -> None:
        ...


@dataclass(frozen=True)
class CameraServiceStatus:
    status: CameraStatus
    source_type: CameraSourceType
    is_running: bool
    message: str
    last_error: str | None = None
    source_display: str | None = None
    privacy_mode: str = PRIVACY_MODE
    requested_width: int | None = None
    requested_height: int | None = None
    requested_fps: int | None = None
    actual_width: int | None = None
    actual_height: int | None = None
    actual_fps: int | None = None
    backend_name: str | None = None
    buffer_size: int | None = None
    fourcc: str | None = None
    performance_mode: str | None = None


class CameraService:
    """Camera lifecycle controller with safe failure behavior."""

    def __init__(
        self,
        source: CameraSource = 0,
        capture_factory: Callable[[CameraSource], CaptureDevice] | None = None,
        requested_width: int | None = None,
        requested_height: int | None = None,
        requested_fps: int | None = None,
        buffer_size: int | None = None,
        fourcc: str | None = None,
    ) -> None:
        self._capture_factory = capture_factory or _default_capture_factory
        self._capture: CaptureDevice | None = None
        self._source: CameraSource | None = None
        self._source_type: CameraSourceType = "unknown"
        self._last_error: str | None = None

        # Requested configuration parameters
        self._requested_width = requested_width
        self._requested_height = requested_height
        self._requested_fps = requested_fps
        self._buffer_size = buffer_size
        self._fourcc = fourcc

        # Actual properties applied
        self._actual_width: int | None = None
        self._actual_height: int | None = None
        self._actual_fps: int | None = None
        self._actual_buffer_size: int | None = None
        self._actual_fourcc: str | None = None
        self._backend_name: str | None = None
        self._performance_mode: str | None = None

        self._status = CameraServiceStatus(
            status="not_started",
            source_type="unknown",
            is_running=False,
            message="Camera service has not been started.",
            last_error=None,
            source_display=None,
        )

        # Load environment defaults if not explicitly passed
        from app.config import get_settings
        settings = get_settings()

        req_w = requested_width if requested_width is not None else settings.camera_width
        req_h = requested_height if requested_height is not None else settings.camera_height
        req_f = requested_fps if requested_fps is not None else settings.camera_fps
        buf_s = buffer_size if buffer_size is not None else settings.camera_buffer_size
        fcc = fourcc if fourcc is not None else settings.camera_fourcc

        self.configure(source, req_w, req_h, req_f, buf_s, fcc)

    def configure(
        self,
        source: CameraSource,
        requested_width: int | None = None,
        requested_height: int | None = None,
        requested_fps: int | None = None,
        buffer_size: int | None = None,
        fourcc: str | None = None,
    ) -> CameraServiceStatus:
        self.stop()
        self._source = source
        self._source_type = _detect_source_type(source)
        self._last_error = None

        self._requested_width = requested_width
        self._requested_height = requested_height
        self._requested_fps = requested_fps
        self._buffer_size = buffer_size
        self._fourcc = fourcc

        # Reset actual properties
        self._actual_width = None
        self._actual_height = None
        self._actual_fps = None
        self._actual_buffer_size = None
        self._actual_fourcc = None
        self._backend_name = None
        self._performance_mode = None

        if not _is_valid_source(source):
            return self._set_status(
                status="unavailable",
                message="Camera source is unavailable or invalid.",
                last_error="Invalid source. Use webcam index (0+) or non-empty string source.",
            )

        return self._set_status(
            status="configured",
            message="Camera source configured. Capture will start only with explicit /camera/start.",
        )

    def start(self) -> CameraServiceStatus:
        if self.is_running():
            return self._set_status(
                status="running",
                message="Camera is already running.",
            )

        if self._source is None or not _is_valid_source(self._source):
            return self._set_status(
                status="unavailable",
                message="Camera source is unavailable or invalid.",
                last_error="Source is not configured.",
            )

        if self._source_type == "rtsp":
            return self._set_status(
                status="unavailable",
                message="RTSP start is deferred in Phase 1 safety mode.",
                last_error="RTSP connection attempts are disabled to avoid blocking startup paths.",
            )

        self._set_status(status="starting", message="Starting camera capture.")
        try:
            with _silence_native_stderr():
                capture = self._capture_factory(self._source)
        except ModuleNotFoundError:
            return self._set_status(
                status="error",
                message="Camera backend is not available.",
                last_error="OpenCV is not installed in the active environment.",
            )
        except Exception as exc:
            return self._set_status(
                status="error",
                message="Camera failed to start.",
                last_error=str(exc),
            )

        # Apply camera capture settings if CV2 is used
        try:
            import cv2
            if hasattr(capture, "set"):
                if self._requested_width is not None:
                    capture.set(cv2.CAP_PROP_FRAME_WIDTH, float(self._requested_width))
                if self._requested_height is not None:
                    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self._requested_height))
                if self._requested_fps is not None:
                    capture.set(cv2.CAP_PROP_FPS, float(self._requested_fps))
                if self._buffer_size is not None:
                    try:
                        capture.set(cv2.CAP_PROP_BUFFERSIZE, float(self._buffer_size))
                    except Exception:
                        pass
                if self._fourcc is not None and len(self._fourcc) == 4:
                    try:
                        fourcc_code = cv2.VideoWriter_fourcc(*self._fourcc)
                        capture.set(cv2.CAP_PROP_FOURCC, float(fourcc_code))
                    except Exception:
                        pass
        except Exception:
            pass

        with _silence_native_stderr():
            opened = capture is not None and _capture_is_open(capture)

        if not opened:
            _safe_release(capture)
            return self._set_status(
                status="unavailable",
                message="Camera source could not be opened.",
                last_error="Capture open failed.",
            )

        self._capture = capture

        # Read actual properties applied
        try:
            import cv2
            if hasattr(capture, "get"):
                self._actual_width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
                self._actual_height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
                self._actual_fps = int(capture.get(cv2.CAP_PROP_FPS))
                try:
                    self._actual_buffer_size = int(capture.get(cv2.CAP_PROP_BUFFERSIZE))
                except Exception:
                    pass
                try:
                    fcc_val = capture.get(cv2.CAP_PROP_FOURCC)
                    if fcc_val > 0:
                        self._actual_fourcc = "".join([chr((int(fcc_val) >> (8 * i)) & 0xFF) for i in range(4)]).strip()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            if hasattr(capture, "getBackendName"):
                self._backend_name = capture.getBackendName()
            else:
                self._backend_name = "AVFOUNDATION" if sys.platform == "darwin" else "V4L2"
        except Exception:
            self._backend_name = "AVFOUNDATION" if sys.platform == "darwin" else "V4L2"

        # Determine performance mode label
        if self._actual_fps and self._actual_fps >= 30:
            self._performance_mode = "Akıcı Demo"
        elif self._requested_fps and self._requested_fps >= 30:
            self._performance_mode = "Hızlı Demo"
        else:
            self._performance_mode = "Dengeli"

        return self._set_status(
            status="running",
            message="Camera is running.",
            last_error=None,
        )

    def stop(self) -> CameraServiceStatus:
        _safe_release(self._capture)
        self._capture = None
        return self._set_status(
            status="stopped",
            message="Camera is stopped.",
        )

    def read_frame(self) -> Any | None:
        if not self.is_running() or self._capture is None:
            self._set_status(
                status=self._status.status if self._status.status != "running" else "stopped",
                message="Camera is not running; frame is unavailable.",
            )
            return None

        ok, frame = self._capture.read()
        if not ok or frame is None:
            _safe_release(self._capture)
            self._capture = None
            self._set_status(
                status="error",
                message="Camera frame read failed.",
                last_error="Frame read returned empty result.",
            )
            return None

        # Frame is returned in memory only and is never written to disk here.
        return frame

    def is_running(self) -> bool:
        return self._capture is not None and self._status.status == "running"

    def get_status(self) -> CameraServiceStatus:
        return self._status

    def _set_status(
        self,
        status: CameraStatus,
        message: str,
        last_error: str | None = None,
    ) -> CameraServiceStatus:
        if last_error is not None:
            self._last_error = last_error
        elif status in {"configured", "running", "stopped"}:
            self._last_error = None

        self._status = CameraServiceStatus(
            status=status,
            source_type=self._source_type,
            is_running=self._capture is not None and status == "running",
            message=message,
            last_error=self._last_error,
            source_display=_mask_source(self._source),
            privacy_mode=PRIVACY_MODE,
            requested_width=self._requested_width,
            requested_height=self._requested_height,
            requested_fps=self._requested_fps,
            actual_width=self._actual_width,
            actual_height=self._actual_height,
            actual_fps=self._actual_fps,
            backend_name=self._backend_name,
            buffer_size=self._actual_buffer_size or self._buffer_size,
            fourcc=self._actual_fourcc or self._fourcc,
            performance_mode=self._performance_mode,
        )
        return self._status


def _default_capture_factory(source: CameraSource) -> CaptureDevice:
    import cv2

    return cv2.VideoCapture(source)


def _is_valid_source(source: CameraSource | None) -> bool:
    if isinstance(source, int):
        return source >= 0
    if isinstance(source, str):
        return bool(source.strip())
    return False


def _detect_source_type(source: CameraSource | None) -> CameraSourceType:
    if isinstance(source, int):
        return "webcam"
    if not isinstance(source, str):
        return "unknown"
    normalized = source.strip().lower()
    if normalized.startswith("rtsp://") or normalized.startswith("rtsps://"):
        return "rtsp"
    if "://" in normalized:
        return "unknown"
    if normalized:
        return "file"
    return "unknown"


def _mask_source(source: CameraSource | None) -> str | None:
    if source is None:
        return None
    if isinstance(source, int):
        return f"webcam:{source}"
    raw = source.strip()
    if not raw:
        return None

    source_type = _detect_source_type(source)
    if source_type == "rtsp":
        parts = urlsplit(raw)
        host = parts.hostname or "hidden-host"
        port = f":{parts.port}" if parts.port else ""
        return f"{parts.scheme}://***@{host}{port}/***"

    if source_type == "file":
        return "file://***"

    return "***"


def _capture_is_open(capture: CaptureDevice) -> bool:
    try:
        return bool(capture.isOpened())
    except Exception:
        return False


def _safe_release(capture: CaptureDevice | None) -> None:
    if capture is None:
        return
    try:
        capture.release()
    except Exception:
        return


@contextmanager
def _silence_native_stderr():
    """Suppress native stderr output from camera backends for safe logging."""

    try:
        stderr_fd = sys.stderr.fileno()
        saved_fd = os.dup(stderr_fd)
    except Exception:
        yield
        return

    try:
        with open(os.devnull, "w", encoding="utf-8") as devnull:
            os.dup2(devnull.fileno(), stderr_fd)
            yield
    finally:
        try:
            os.dup2(saved_fd, stderr_fd)
        finally:
            os.close(saved_fd)
