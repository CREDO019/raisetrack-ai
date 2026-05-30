from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import camera_source_diagnostics as diagnostics  # noqa: E402


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


class FakeFrame:
    shape = (1080, 1920, 3)

    def __init__(self, mean: float = 42.0, variance: float = 12.5) -> None:
        self._mean = mean
        self._variance = variance

    def mean(self) -> float:
        return self._mean

    def var(self) -> float:
        return self._variance


class FakeCapture:
    def __init__(
        self,
        *,
        opened: bool,
        reads: list[bool],
        width: float = 1920,
        height: float = 1080,
        fps: float = 15,
        backend_name: str = "FAKE",
    ) -> None:
        self.opened = opened
        self.reads = list(reads)
        self.values = {3: width, 4: height, 5: fps}
        self.backend_name = backend_name
        self.released = False

    def isOpened(self) -> bool:
        return self.opened

    def read(self):
        ok = self.reads.pop(0) if self.reads else False
        return ok, FakeFrame() if ok else None

    def get(self, prop_id: int) -> float:
        return self.values.get(prop_id, 0.0)

    def getBackendName(self) -> str:
        return self.backend_name

    def release(self) -> None:
        self.released = True


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def test_parse_sources_and_args() -> None:
    assert diagnostics.parse_sources("0,1,rtsp://example.local/live") == [
        0,
        1,
        "rtsp://example.local/live",
    ]
    args = diagnostics.build_parser().parse_args(["--sources", "0,1", "--samples", "2", "--delay-ms", "0"])
    assert args.sources == "0,1"
    assert args.samples == 2
    assert args.delay_ms == 0


def test_diagnose_source_success_metadata_only() -> None:
    result = diagnostics.diagnose_source(
        0,
        samples=3,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True, True, False]),
    )
    metadata = result.as_metadata()

    assert result.ready is True
    assert metadata["opened"] is True
    assert metadata["successful_reads"] == 2
    assert metadata["failed_reads"] == 1
    assert metadata["width"] == 1920
    assert metadata["height"] == 1080
    assert metadata["brightness_mean"] == 42.0
    assert metadata["frame_variance"] == 12.5
    assert metadata["suspected_source_type"] == "continuity_camera_possible"
    _assert_no_forbidden_keys(metadata)


def test_diagnose_source_unavailable_controlled() -> None:
    result = diagnostics.diagnose_source(
        2,
        samples=2,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=False, reads=[]),
    )

    assert result.ready is False
    assert result.suspected_source_type == "unavailable"
    assert result.successful_reads == 0


def test_run_diagnostics_status_and_exit_policy() -> None:
    ready_report = diagnostics.run_diagnostics(
        [0],
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
    )
    empty_report = diagnostics.run_diagnostics(
        [0],
        samples=1,
        delay_ms=0,
        strict=True,
        capture_factory=lambda source: FakeCapture(opened=False, reads=[]),
    )

    assert ready_report.status == "READY"
    assert ready_report.ready_source == 0
    assert ready_report.exit_code == 0
    assert empty_report.status == "NO_CAMERA_AVAILABLE"
    assert empty_report.exit_code == 1


def test_json_output_parseable_and_metadata_only(capsys) -> None:
    report = diagnostics.run_diagnostics(
        [0],
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
    )
    diagnostics.print_report(report, json_output=True)

    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "READY"
    _assert_no_forbidden_keys(payload)


def test_text_output_contains_completion_and_possible_not_certain(capsys) -> None:
    report = diagnostics.run_diagnostics(
        [0],
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
    )
    diagnostics.print_report(report)

    output = capsys.readouterr().out.lower()
    assert "camera source diagnostics complete" in output
    assert "continuity_camera_possible" in output
    assert "not a positive identification" in output
    assert "base64" not in output
    assert "data:image" not in output


def test_script_does_not_display_or_write_files() -> None:
    text = Path("scripts/camera_source_diagnostics.py").read_text(encoding="utf-8")

    assert ".imshow" not in text
    assert ".imwrite" not in text
    assert "write_text" not in text
    assert "write_bytes" not in text
    assert "with open(" not in text
    assert "Path.open" not in text
