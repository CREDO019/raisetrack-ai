from pathlib import Path

from app.services.camera_service import CameraService


class FakeCapture:
    def __init__(self, opened=True, frames=None):
        self._opened = opened
        self._frames = list(frames or [])
        self.released = False

    def isOpened(self):
        return self._opened

    def read(self):
        if not self._frames:
            return False, None
        return True, self._frames.pop(0)

    def release(self):
        self.released = True
        self._opened = False


def test_initial_status_is_not_started_and_configured_source_type():
    service = CameraService(source=0)
    status = service.get_status()

    assert status.status == "configured"
    assert status.source_type == "webcam"
    assert status.is_running is False


def test_configure_webcam_source_sets_configured_status():
    service = CameraService(source=0)
    status = service.configure(1)

    assert status.status == "configured"
    assert status.source_type == "webcam"
    assert status.source_display == "webcam:1"


def test_configure_rtsp_source_masks_response():
    service = CameraService(source=0)
    status = service.configure("rtsp://user:secret@camera.local:554/stream/main")

    assert status.status == "configured"
    assert status.source_type == "rtsp"
    assert status.source_display == "rtsp://***@camera.local:554/***"
    assert "secret" not in (status.source_display or "")
    assert "stream/main" not in (status.source_display or "")


def test_start_success_with_mock_capture():
    capture = FakeCapture(opened=True, frames=[object()])
    service = CameraService(source=0, capture_factory=lambda source: capture)
    service.configure(0)

    status = service.start()

    assert status.status == "running"
    assert status.is_running is True
    assert service.is_running() is True


def test_start_failure_with_unopenable_source():
    capture = FakeCapture(opened=False)
    service = CameraService(source=0, capture_factory=lambda source: capture)
    service.configure(0)

    status = service.start()

    assert status.status == "unavailable"
    assert status.is_running is False
    assert status.last_error is not None


def test_rtsp_start_is_deferred_in_phase_1():
    service = CameraService(source="rtsp://user:secret@camera.local:554/live/main")

    status = service.start()

    assert status.status == "unavailable"
    assert status.source_type == "rtsp"
    assert "deferred" in status.message.lower()
    assert service.is_running() is False


def test_stop_is_idempotent():
    capture = FakeCapture(opened=True, frames=[object()])
    service = CameraService(source=0, capture_factory=lambda source: capture)
    service.start()

    first = service.stop()
    second = service.stop()

    assert first.status == "stopped"
    assert second.status == "stopped"
    assert service.is_running() is False


def test_read_frame_when_not_running_returns_none():
    service = CameraService(source=0)
    service.stop()

    frame = service.read_frame()

    assert frame is None
    assert service.get_status().is_running is False


def test_no_frame_file_is_written(tmp_path, monkeypatch):
    capture = FakeCapture(opened=True, frames=[object()])
    service = CameraService(source=0, capture_factory=lambda source: capture)
    monkeypatch.chdir(tmp_path)

    service.configure(0)
    service.start()
    _ = service.read_frame()
    service.stop()

    assert list(Path(tmp_path).iterdir()) == []


def test_camera_service_configures_properties_correctly():
    service = CameraService(
        source=0,
        requested_width=1280,
        requested_height=720,
        requested_fps=30,
        buffer_size=1,
        fourcc="MJPG"
    )
    status = service.get_status()
    assert status.requested_width == 1280
    assert status.requested_height == 720
    assert status.requested_fps == 30
    assert status.buffer_size == 1
    assert status.fourcc == "MJPG"
