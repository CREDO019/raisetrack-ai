from __future__ import annotations

import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import local_camera_probe as probe  # noqa: E402


class ShapeFrame:
    shape = (480, 640, 3)


class FakeCapture:
    def __init__(self, *, opened: bool, read_ok: bool, width: float = 640, height: float = 480, fps: float = 30) -> None:
        self.opened = opened
        self.read_ok = read_ok
        self.released = False
        self.values = {3: width, 4: height, 5: fps}

    def isOpened(self) -> bool:
        return self.opened

    def read(self):
        return self.read_ok, ShapeFrame() if self.read_ok else None

    def get(self, prop_id: int) -> float:
        return self.values.get(prop_id, 0.0)

    def release(self) -> None:
        self.released = True
        self.opened = False


def test_parse_sources() -> None:
    assert probe.parse_sources("0,1,2") == [0, 1, 2]
    assert probe.parse_sources("0, rtsp://example.local/live") == [0, "rtsp://example.local/live"]


def test_probe_success_metadata_only() -> None:
    result = probe.probe_source(0, capture_factory=lambda source: FakeCapture(opened=True, read_ok=True))
    metadata = result.as_metadata()

    assert result.ready is True
    assert metadata["opened"] is True
    assert metadata["read_ok"] is True
    assert metadata["width"] == 640
    assert metadata["height"] == 480
    assert "frame" not in metadata
    assert "image" not in metadata
    assert "video" not in metadata
    assert "base64" not in metadata


def test_probe_failure_controlled() -> None:
    result = probe.probe_source(1, capture_factory=lambda source: FakeCapture(opened=False, read_ok=False))

    assert result.ready is False
    assert result.opened is False
    assert result.read_ok is False


def test_run_probe_ready_when_one_source_reads() -> None:
    def factory(source):
        return FakeCapture(opened=source == 1, read_ok=source == 1)

    report = probe.run_probe([0, 1, 2], capture_factory=factory)

    assert report.status == "READY"
    assert report.exit_code == 0


def test_run_probe_no_camera_available_non_strict_exit_zero() -> None:
    report = probe.run_probe([0, 1], capture_factory=lambda source: FakeCapture(opened=False, read_ok=False))

    assert report.status == "NO_CAMERA_AVAILABLE"
    assert report.exit_code == 0


def test_run_probe_no_camera_available_strict_exit_one() -> None:
    report = probe.run_probe(
        [0, 1],
        strict=True,
        capture_factory=lambda source: FakeCapture(opened=False, read_ok=False),
    )

    assert report.status == "NO_CAMERA_AVAILABLE"
    assert report.exit_code == 1


def test_print_report_contains_metadata_only(capsys) -> None:
    report = probe.run_probe([0], capture_factory=lambda source: FakeCapture(opened=True, read_ok=True))
    probe.print_report(report)

    output = capsys.readouterr().out.lower()
    assert "local camera probe: ready" in output
    assert "base64" not in output
    assert "data:image" not in output


def test_script_does_not_use_display_or_file_write() -> None:
    text = Path("scripts/local_camera_probe.py").read_text(encoding="utf-8")

    assert ".imshow" not in text
    assert ".imwrite" not in text
    assert "write_text" not in text
    assert "write_bytes" not in text
    assert "with open(" not in text
    assert "Path.open" not in text
