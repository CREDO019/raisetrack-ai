"""Queue view generated from event state machine snapshots."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from app.models.schemas import EventSnapshotResponse, QueueItem, QueueSnapshot, RaiseEventMetadata
from app.services.event_state_machine import HandRaiseStateMachine


class QueueService:
    def __init__(self, state_machine: HandRaiseStateMachine | None = None) -> None:
        self._state_machine = state_machine

    def bind_state_machine(self, state_machine: HandRaiseStateMachine) -> None:
        self._state_machine = state_machine

    def apply_event(self, event: RaiseEventMetadata) -> RaiseEventMetadata:
        """Backward-compatible hook for existing route flow."""
        return event

    def snapshot(self) -> QueueSnapshot:
        if self._state_machine is None:
            return QueueSnapshot(items=[], queue=[], count=0, counts={})

        snapshots = self._state_machine.summary()
        queue = self.get_queue(snapshots)
        counts = {item.zone_id: item.raise_count for item in snapshots if item.raise_count > 0}
        return QueueSnapshot(
            items=queue,
            queue=queue,
            count=len(queue),
            counts=counts,
        )

    def reset(self, zone_id: str | None = None) -> None:
        if self._state_machine is None:
            return
        self._state_machine.reset(zone_id=zone_id)

    def get_queue(self, snapshots: Iterable[EventSnapshotResponse]) -> list[QueueItem]:
        operational = [
            snapshot
            for snapshot in snapshots
            if snapshot.state in {"ACTIVE_REQUEST", "ASSIGNED"}
        ]
        operational.sort(
            key=lambda snapshot: (
                0 if snapshot.state == "ASSIGNED" else 1,
                snapshot.active_since or snapshot.first_seen_at or _max_utc(),
                snapshot.raise_count,
                snapshot.zone_id,
            )
        )

        items: list[QueueItem] = []
        for index, snapshot in enumerate(operational, start=1):
            items.append(
                QueueItem(
                    zone_id=snapshot.zone_id,
                    state=snapshot.state,
                    raise_count=snapshot.raise_count,
                    active_since=snapshot.active_since,
                    duration_ms=snapshot.duration_ms,
                    confidence=snapshot.confidence,
                    priority_rank=index,
                )
            )
        return items


def _max_utc() -> datetime:
    return datetime.max.replace(tzinfo=timezone.utc)
