from datetime import datetime, timezone

from app.models.schemas import EventSnapshotResponse
from app.services.queue_service import QueueService


BASE_TIME = datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc)


def snapshot(
    zone_id: str,
    state: str,
    *,
    raise_count: int,
    active_since: datetime | None,
    duration_ms: int = 0,
    confidence: float = 1.0,
) -> EventSnapshotResponse:
    return EventSnapshotResponse(
        zone_id=zone_id,
        state=state,  # type: ignore[arg-type]
        raise_count=raise_count,
        active_since=active_since,
        duration_ms=duration_ms,
        confidence=confidence,
    )


def test_queue_prioritizes_assigned_then_active_order():
    service = QueueService()
    items = service.get_queue(
        [
            snapshot(
                "seat-c1",
                "ACTIVE_REQUEST",
                raise_count=2,
                active_since=BASE_TIME,
                duration_ms=1000,
            ),
            snapshot(
                "seat-a1",
                "ASSIGNED",
                raise_count=1,
                active_since=BASE_TIME,
                duration_ms=1100,
            ),
            snapshot(
                "seat-b1",
                "ACTIVE_REQUEST",
                raise_count=1,
                active_since=BASE_TIME,
                duration_ms=1200,
            ),
        ]
    )

    assert [item.zone_id for item in items] == ["seat-a1", "seat-b1", "seat-c1"]
    assert [item.priority_rank for item in items] == [1, 2, 3]
    assert items[0].state == "ASSIGNED"


def test_active_since_older_is_ranked_first_for_active_requests():
    service = QueueService()
    items = service.get_queue(
        [
            snapshot(
                "seat-a2",
                "ACTIVE_REQUEST",
                raise_count=1,
                active_since=datetime(2026, 5, 23, 10, 0, 3, tzinfo=timezone.utc),
            ),
            snapshot(
                "seat-a1",
                "ACTIVE_REQUEST",
                raise_count=2,
                active_since=datetime(2026, 5, 23, 10, 0, 1, tzinfo=timezone.utc),
            ),
        ]
    )

    assert [item.zone_id for item in items] == ["seat-a1", "seat-a2"]


def test_raise_count_and_zone_id_tie_breakers_are_deterministic():
    service = QueueService()
    same_time = datetime(2026, 5, 23, 10, 0, 1, tzinfo=timezone.utc)
    items = service.get_queue(
        [
            snapshot("seat-b1", "ACTIVE_REQUEST", raise_count=1, active_since=same_time),
            snapshot("seat-a1", "ACTIVE_REQUEST", raise_count=1, active_since=same_time),
            snapshot("seat-c1", "ACTIVE_REQUEST", raise_count=2, active_since=same_time),
        ]
    )

    assert [item.zone_id for item in items] == ["seat-a1", "seat-b1", "seat-c1"]
