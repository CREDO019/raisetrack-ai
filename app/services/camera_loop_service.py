"""Controlled local camera loop for metadata-only detection ticks."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from app.models.schemas import (
    CameraLoopLastReason,
    CameraLoopStatusResponse,
    DetectionAdapterName,
    DetectionPipelineRunResponse,
)
from app.services.detection_pipeline import DetectionPipeline


MIN_INTERVAL_MS = 100
MAX_LAST_RESULTS = 20
PRIVACY_MODE = "metadata_only_no_frame_storage"
BroadcastCallback = Callable[[dict], Awaitable[None]]


class CameraLoopService:
    """Runs DetectionPipeline.run_once at a controlled interval.

    The service stores only metadata responses. It never stores frames and never
    exposes raw media.
    """

    def __init__(
        self,
        *,
        detection_pipeline: DetectionPipeline,
        broadcast_callback: BroadcastCallback | None = None,
    ) -> None:
        self.detection_pipeline = detection_pipeline
        self.broadcast_callback = broadcast_callback
        self.adapter: DetectionAdapterName = "mediapipe"
        self.interval_ms = 1000
        self.max_iterations: int | None = None
        self.tick_count = 0
        self.accepted_count = 0
        self.last_reason: CameraLoopLastReason | None = "not_run"
        self.last_error: str | None = None
        self.last_run_at: datetime | None = None
        self.last_results: list[DetectionPipelineRunResponse] = []
        self._running = False
        self._task: asyncio.Task | None = None

    def configure(
        self,
        adapter: DetectionAdapterName = "mediapipe",
        interval_ms: int = 1000,
        max_iterations: int | None = None,
    ) -> CameraLoopStatusResponse:
        if self.is_running():
            self.stop()
        self.adapter = adapter
        self.interval_ms = max(MIN_INTERVAL_MS, int(interval_ms))
        self.max_iterations = max_iterations
        self.last_error = None
        return self.get_status()

    def start(self) -> CameraLoopStatusResponse:
        if self.is_running():
            return self.get_status()

        self._running = True
        self.last_error = None
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self.last_error = "No running asyncio loop; background task was not started."
            return self.get_status()

        self._task = loop.create_task(self._run_loop())
        return self.get_status()

    def stop(self) -> CameraLoopStatusResponse:
        self._running = False
        if self._task is not None and not self._task.done():
            self._task.cancel()
        self._task = None
        return self.get_status()

    def is_running(self) -> bool:
        return self._running

    def get_status(self) -> CameraLoopStatusResponse:
        return CameraLoopStatusResponse(
            running=self.is_running(),
            adapter=self.adapter,
            interval_ms=self.interval_ms,
            max_iterations=self.max_iterations,
            tick_count=self.tick_count,
            accepted_count=self.accepted_count,
            last_reason=self.last_reason,
            last_error=self.last_error,
            last_run_at=self.last_run_at,
            last_results=list(self.last_results),
            privacy_mode=PRIVACY_MODE,
        )

    def run_tick(self) -> DetectionPipelineRunResponse:
        try:
            result = self.detection_pipeline.run_once(adapter_name=self.adapter)
            self.tick_count += 1
            if result.accepted:
                self.accepted_count += 1
            self.last_reason = "accepted" if result.accepted else (result.reason or "not_run")
            self.last_error = None
            self.last_run_at = datetime.now(timezone.utc)
            self.last_results.append(result)
            if len(self.last_results) > MAX_LAST_RESULTS:
                self.last_results = self.last_results[-MAX_LAST_RESULTS:]
            if self.max_iterations is not None and self.tick_count >= self.max_iterations:
                self._running = False
            return result
        except Exception as exc:
            self.tick_count += 1
            self.last_reason = "error"
            self.last_error = str(exc)
            self.last_run_at = datetime.now(timezone.utc)
            result = DetectionPipelineRunResponse(
                accepted=False,
                adapter=self.adapter,
                frame_processed=False,
                observation_count=0,
                results=[],
                queue=self.detection_pipeline.queue_service.snapshot(),
                reason="adapter_unavailable",
                message=f"Camera loop tick failed safely: {exc}",
            )
            self.last_results.append(result)
            if len(self.last_results) > MAX_LAST_RESULTS:
                self.last_results = self.last_results[-MAX_LAST_RESULTS:]
            if self.max_iterations is not None and self.tick_count >= self.max_iterations:
                self._running = False
            return result

    def reset_stats(self) -> CameraLoopStatusResponse:
        self.tick_count = 0
        self.accepted_count = 0
        self.last_reason = "not_run"
        self.last_error = None
        self.last_run_at = None
        self.last_results = []
        return self.get_status()

    async def run_tick_and_broadcast(self) -> DetectionPipelineRunResponse:
        result = self.run_tick()
        await self.broadcast_tick(result)
        return result

    async def broadcast_tick(self, result: DetectionPipelineRunResponse) -> None:
        if self.broadcast_callback is None:
            return

        event_payload = None
        for item in result.results:
            if item.event is not None:
                event_payload = item.event.model_dump(mode="json")
                break

        status_payload = self.get_status().model_dump(mode="json", exclude={"last_results"})
        payload = {
            "type": "loop_update",
            "source": "camera_loop",
            "loop": status_payload,
            "event": event_payload,
            "queue": result.queue.model_dump(mode="json"),
        }
        try:
            await self.broadcast_callback(payload)
        except Exception as exc:
            self.last_error = f"Loop broadcast failed: {exc}"

    async def _run_loop(self) -> None:
        try:
            while self._running:
                if self.max_iterations is not None and self.tick_count >= self.max_iterations:
                    self._running = False
                    break
                await self.run_tick_and_broadcast()
                if not self._running:
                    break
                await asyncio.sleep(self.interval_ms / 1000.0)
        except asyncio.CancelledError:
            self._running = False
            raise
        finally:
            self._running = False
            self._task = None
