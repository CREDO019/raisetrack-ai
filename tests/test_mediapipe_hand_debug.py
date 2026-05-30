from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


_ROOT_DIR = Path(__file__).parent.parent
_SCRIPTS_DIR = _ROOT_DIR / "scripts"
for path in (_ROOT_DIR, _SCRIPTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from app.services.detection_adapter import DetectionObservation  # noqa: E402
import mediapipe_hand_debug as hand_debug  # noqa: E402


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


class FakeFrame:
    shape = (480, 640, 3)


class FakeCapture:
    def __init__(self, *, opened: bool = True, reads: list[bool] | None = None) -> None:
        self.opened = opened
        self.reads = list(reads if reads is not None else [True])
        self.released = False

    def isOpened(self) -> bool:
        return self.opened

    def read(self):
        ok = self.reads.pop(0) if self.reads else False
        return ok, FakeFrame() if ok else None

    def release(self) -> None:
        self.released = True


class FakeAdapter:
    def __init__(
        self,
        *,
        available: bool,
        api: str = "tasks",
        model_asset_status: str = "configured",
        observations: list[DetectionObservation] | None = None,
        message: str = "fake adapter",
    ) -> None:
        self.available = available
        self.api = api
        self.model_asset_status = model_asset_status
        self.observations = observations or []
        self.message = message
        self.closed = False

    def get_status(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "api": self.api,
            "message": self.message,
            "model_asset_status": self.model_asset_status,
            "privacy_mode": "metadata_only_no_frame_storage",
        }

    def process_frame(self, frame, observed_at=None):
        _ = frame
        _ = observed_at
        return list(self.observations)

    def close(self) -> None:
        self.closed = True


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def test_cli_parse() -> None:
    args = hand_debug.build_parser().parse_args(["--source", "1", "--samples", "3", "--delay-ms", "0"])

    assert args.source == "1"
    assert args.samples == 3
    assert args.delay_ms == 0


def test_model_asset_missing_controlled_status() -> None:
    report = hand_debug.run_hand_debug(
        source=0,
        samples=2,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True, True]),
        adapter_factory=lambda model_path: FakeAdapter(
            available=False,
            model_asset_status="not_configured",
            message="MediaPipe Tasks available but hand landmarker model asset is not configured.",
        ),
    )

    assert report.status == "MODEL_ASSET_MISSING"
    assert report.frames_read == 2
    assert {sample.reason for sample in report.sample_results} == {"model_asset_missing"}
    assert report.exit_code == 0


def test_adapter_unavailable_is_not_reported_as_model_asset_missing() -> None:
    report = hand_debug.run_hand_debug(
        source=0,
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
        adapter_factory=lambda model_path: FakeAdapter(
            available=False,
            api="none",
            model_asset_status="not_configured",
            message="MediaPipe is not available.",
        ),
    )

    assert report.status == "ADAPTER_UNAVAILABLE"
    assert report.sample_results[0].reason == "adapter_unavailable"


def test_no_hand_detected_controlled_status() -> None:
    report = hand_debug.run_hand_debug(
        source=0,
        samples=2,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True, True]),
        adapter_factory=lambda model_path: FakeAdapter(available=True, observations=[]),
    )

    assert report.status == "NO_HAND_DETECTED"
    assert report.frames_read == 2
    assert report.observations == 0
    assert {sample.reason for sample in report.sample_results} == {"no_hand_landmarks"}


def test_mocked_observation_returns_hand_detected() -> None:
    observation = DetectionObservation(
        source="mediapipe",
        mode="point",
        zone_id=None,
        x=120,
        y=80,
        hand_raised=True,
        confidence=0.91,
        metadata={"adapter_api": "tasks"},
    )
    report = hand_debug.run_hand_debug(
        source=0,
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
        adapter_factory=lambda model_path: FakeAdapter(available=True, observations=[observation]),
    )

    assert report.status == "HAND_DETECTED"
    assert report.observations == 1
    assert report.hands_detected == 1
    assert report.raised_count == 1
    assert report.best_confidence == 0.91
    assert report.sample_results[0].x == 120


def test_strict_mode_exit_policy() -> None:
    no_hand = hand_debug.run_hand_debug(
        source=0,
        samples=1,
        delay_ms=0,
        strict=True,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
        adapter_factory=lambda model_path: FakeAdapter(available=True, observations=[]),
    )
    detected = hand_debug.run_hand_debug(
        source=0,
        samples=1,
        delay_ms=0,
        strict=True,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
        adapter_factory=lambda model_path: FakeAdapter(
            available=True,
            observations=[
                DetectionObservation(
                    source="mediapipe",
                    mode="point",
                    zone_id=None,
                    x=10,
                    y=10,
                    hand_raised=True,
                    confidence=0.8,
                )
            ],
        ),
    )

    assert no_hand.exit_code == 1
    assert detected.exit_code == 0


def test_json_output_parseable_and_metadata_only(capsys) -> None:
    report = hand_debug.run_hand_debug(
        source=0,
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
        adapter_factory=lambda model_path: FakeAdapter(available=True, observations=[]),
    )
    hand_debug.print_report(report, json_output=True)

    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "NO_HAND_DETECTED"
    _assert_no_forbidden_keys(payload)


def test_text_output_metadata_only(capsys) -> None:
    report = hand_debug.run_hand_debug(
        source=0,
        samples=1,
        delay_ms=0,
        capture_factory=lambda source: FakeCapture(opened=True, reads=[True]),
        adapter_factory=lambda model_path: FakeAdapter(available=True, observations=[]),
    )
    hand_debug.print_report(report)

    output = capsys.readouterr().out.lower()
    assert "hand debug: no_hand_detected" in output
    assert "base64" not in output
    assert "data:image" not in output


def test_script_does_not_display_or_write_files() -> None:
    text = Path("scripts/mediapipe_hand_debug.py").read_text(encoding="utf-8")

    assert ".imshow" not in text
    assert ".imwrite" not in text
    assert "write_text" not in text
    assert "write_bytes" not in text
    assert "with open(" not in text
    assert "Path.open" not in text
