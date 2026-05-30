from __future__ import annotations

import asyncio
from pathlib import Path

import sys

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from camera_smoke import scan_for_raw_media  # noqa: E402

from app.models.schemas import DetectionPipelineRunResponse, QueueSnapshot
from app.services.camera_loop_service import MIN_INTERVAL_MS, CameraLoopService


class FakePipeline:
    def __init__(self, *, accepted: bool = False, reason: str | None = "camera_not_running") -> None:
        self.calls = 0
        self.accepted = accepted
        self.reason = reason
        self.queue_service = type("QueueService", (), {"snapshot": lambda _self: QueueSnapshot(items=[], count=0)})()

    def run_once(self, adapter_name="mediapipe"):
        self.calls += 1
        return DetectionPipelineRunResponse(
            accepted=self.accepted,
            adapter=adapter_name,
            frame_processed=self.accepted,
            observation_count=1 if self.accepted else 0,
            results=[],
            queue=QueueSnapshot(items=[], count=0),
            reason=None if self.accepted else self.reason,
            message="fake pipeline result",
        )


def test_initial_status_stopped() -> None:
    service = CameraLoopService(detection_pipeline=FakePipeline())
    status = service.get_status()

    assert status.running is False
    assert status.adapter == "mediapipe"
    assert status.tick_count == 0
    assert status.privacy_mode == "metadata_only_no_frame_storage"


def test_configure_clamps_interval_minimum() -> None:
    service = CameraLoopService(detection_pipeline=FakePipeline())
    status = service.configure(adapter="fake", interval_ms=1, max_iterations=5)

    assert status.adapter == "fake"
    assert status.interval_ms == MIN_INTERVAL_MS
    assert status.max_iterations == 5


def test_start_stop_idempotent_without_running_loop() -> None:
    service = CameraLoopService(detection_pipeline=FakePipeline())

    first = service.start()
    second = service.start()
    stop1 = service.stop()
    stop2 = service.stop()

    assert first.running is True
    assert second.running is True
    assert stop1.running is False
    assert stop2.running is False


def test_run_tick_calls_detection_pipeline_and_updates_stats() -> None:
    pipeline = FakePipeline(accepted=True, reason=None)
    service = CameraLoopService(detection_pipeline=pipeline)
    service.configure(adapter="fake", interval_ms=500)

    result = service.run_tick()
    status = service.get_status()

    assert pipeline.calls == 1
    assert result.accepted is True
    assert status.tick_count == 1
    assert status.accepted_count == 1
    assert status.last_reason == "accepted"


def test_camera_not_running_controlled_result() -> None:
    service = CameraLoopService(detection_pipeline=FakePipeline(accepted=False, reason="camera_not_running"))
    result = service.run_tick()

    assert result.accepted is False
    assert result.reason == "camera_not_running"
    assert service.get_status().last_reason == "camera_not_running"


def test_max_iterations_stops_background_loop() -> None:
    async def run_case() -> None:
        service = CameraLoopService(detection_pipeline=FakePipeline())
        service.configure(adapter="fake", interval_ms=250, max_iterations=2)
        service.start()
        await asyncio.sleep(0.65)
        assert service.is_running() is False
        assert service.get_status().tick_count == 2

    asyncio.run(run_case())


def test_reset_stats() -> None:
    service = CameraLoopService(detection_pipeline=FakePipeline(accepted=True, reason=None))
    service.run_tick()
    status = service.reset_stats()

    assert status.tick_count == 0
    assert status.accepted_count == 0
    assert status.last_results == []
    assert status.last_reason == "not_run"


def test_status_and_results_metadata_only() -> None:
    service = CameraLoopService(detection_pipeline=FakePipeline())
    service.run_tick()

    payload = service.get_status().model_dump(mode="json")

    assert scan_for_raw_media(payload) == []
