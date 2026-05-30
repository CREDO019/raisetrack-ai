"""Temporal state machine for zone-based hand-raise events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable

from app.models.schemas import EventSnapshotResponse, EventState, EventType, RaiseEventMetadata


@dataclass
class ZoneEventState:
    zone_id: str
    state: EventState = "IDLE"
    raise_count: int = 0
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    active_since: datetime | None = None
    confidence: float = 0.0
    last_event_id: str | None = None
    cooldown_until: datetime | None = None


@dataclass(frozen=True)
class StateMachineResult:
    snapshot: EventSnapshotResponse
    emitted_events: list[RaiseEventMetadata]


class HandRaiseStateMachine:
    """Deterministic temporal transitions for anonymous hand-raise requests."""

    def __init__(self, confirmation_seconds: float = 1.5, cooldown_seconds: float = 1.0) -> None:
        if confirmation_seconds <= 0:
            raise ValueError("confirmation_seconds must be greater than zero.")
        if cooldown_seconds < 0:
            raise ValueError("cooldown_seconds must be zero or greater.")

        self.confirmation_seconds = confirmation_seconds
        self.cooldown_seconds = cooldown_seconds
        self._states: dict[str, ZoneEventState] = {}

    def process_observation(
        self,
        zone_id: str,
        hand_raised: bool,
        confidence: float = 1.0,
        observed_at: datetime | None = None,
    ) -> StateMachineResult:
        observed_at = _normalize_time(observed_at)
        confidence = _normalize_confidence(confidence)
        state = self._get_or_create_state(zone_id)
        self._progress_time_based_states(state, observed_at)

        emitted_events: list[RaiseEventMetadata] = []

        if state.state == "COOLDOWN":
            state.last_seen_at = observed_at
            state.confidence = confidence
            return StateMachineResult(
                snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
                emitted_events=emitted_events,
            )

        if state.state == "IDLE":
            if hand_raised:
                state.state = "CANDIDATE"
                state.first_seen_at = observed_at
                state.last_seen_at = observed_at
                state.active_since = None
                state.cooldown_until = None
                state.confidence = confidence
                event = _build_event(
                    zone_id=zone_id,
                    event_type="raise_started",
                    observed_at=observed_at,
                    raise_count=state.raise_count,
                )
                state.last_event_id = event.event_id
                emitted_events.append(event)
            else:
                state.last_seen_at = observed_at
                state.confidence = confidence

            return StateMachineResult(
                snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
                emitted_events=emitted_events,
            )

        if state.state == "CANDIDATE":
            if hand_raised:
                state.last_seen_at = observed_at
                state.confidence = confidence
                if _duration_seconds(state) >= self.confirmation_seconds:
                    state.state = "ACTIVE_REQUEST"
                    state.active_since = observed_at
                    state.raise_count += 1
                    event = _build_event(
                        zone_id=zone_id,
                        event_type="raise_confirmed",
                        observed_at=observed_at,
                        raise_count=state.raise_count,
                    )
                    state.last_event_id = event.event_id
                    emitted_events.append(event)
            else:
                state.state = "IDLE"
                state.first_seen_at = None
                state.last_seen_at = observed_at
                state.active_since = None
                state.cooldown_until = None
                state.confidence = confidence
                event = _build_event(
                    zone_id=zone_id,
                    event_type="raise_cancelled",
                    observed_at=observed_at,
                    raise_count=state.raise_count,
                )
                state.last_event_id = event.event_id
                emitted_events.append(event)

            return StateMachineResult(
                snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
                emitted_events=emitted_events,
            )

        if state.state == "ACTIVE_REQUEST":
            if hand_raised:
                state.last_seen_at = observed_at
                state.confidence = confidence
            else:
                self._enter_cooldown(state, observed_at=observed_at, confidence=confidence)
                event = _build_event(
                    zone_id=zone_id,
                    event_type="raise_lowered",
                    observed_at=observed_at,
                    raise_count=state.raise_count,
                )
                state.last_event_id = event.event_id
                emitted_events.append(event)

            return StateMachineResult(
                snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
                emitted_events=emitted_events,
            )

        if state.state == "ASSIGNED":
            state.last_seen_at = observed_at
            state.confidence = confidence
            return StateMachineResult(
                snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
                emitted_events=emitted_events,
            )

        # SERVED transitions to COOLDOWN on first next observation.
        if state.state == "SERVED":
            self._enter_cooldown(state, observed_at=observed_at, confidence=confidence)
            return StateMachineResult(
                snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
                emitted_events=emitted_events,
            )

        return StateMachineResult(
            snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
            emitted_events=emitted_events,
        )

    def process_detection(
        self,
        zone_id: str,
        hand_candidate: bool,
        confidence: float = 1.0,
        observed_at: datetime | None = None,
    ) -> StateMachineResult:
        """Backward-compatible wrapper for earlier route naming."""
        return self.process_observation(
            zone_id=zone_id,
            hand_raised=hand_candidate,
            confidence=confidence,
            observed_at=observed_at,
        )

    def observe(
        self,
        zone_id: str,
        hand_raised: bool,
        observed_at: datetime | None = None,
    ) -> list[RaiseEventMetadata]:
        """Backward-compatible helper that returns emitted metadata events only."""
        result = self.process_observation(
            zone_id=zone_id,
            hand_raised=hand_raised,
            confidence=1.0,
            observed_at=observed_at,
        )
        return result.emitted_events

    def assign(self, zone_id: str, observed_at: datetime | None = None) -> StateMachineResult:
        observed_at = _normalize_time(observed_at)
        state = self._get_or_create_state(zone_id)
        self._progress_time_based_states(state, observed_at)

        if state.state != "ACTIVE_REQUEST":
            raise ValueError("Only ACTIVE_REQUEST zones can be assigned.")

        state.state = "ASSIGNED"
        state.last_seen_at = observed_at
        event = _build_event(
            zone_id=zone_id,
            event_type="request_assigned",
            observed_at=observed_at,
            raise_count=state.raise_count,
        )
        state.last_event_id = event.event_id
        return StateMachineResult(
            snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
            emitted_events=[event],
        )

    def mark_served(self, zone_id: str, observed_at: datetime | None = None) -> StateMachineResult:
        observed_at = _normalize_time(observed_at)
        state = self._get_or_create_state(zone_id)
        self._progress_time_based_states(state, observed_at)

        if state.state not in {"ACTIVE_REQUEST", "ASSIGNED"}:
            raise ValueError("Only ACTIVE_REQUEST or ASSIGNED zones can be marked served.")

        state.state = "SERVED"
        state.last_seen_at = observed_at
        state.cooldown_until = observed_at + timedelta(seconds=self.cooldown_seconds)
        event = _build_event(
            zone_id=zone_id,
            event_type="request_served",
            observed_at=observed_at,
            raise_count=state.raise_count,
        )
        state.last_event_id = event.event_id
        return StateMachineResult(
            snapshot=self.get_snapshot(zone_id, observed_at=observed_at),
            emitted_events=[event],
        )

    def get_state(self, zone_id: str) -> ZoneEventState | None:
        return self._states.get(zone_id)

    def get_snapshot(
        self,
        zone_id: str,
        observed_at: datetime | None = None,
    ) -> EventSnapshotResponse:
        state = self._states.get(zone_id)
        if state is None:
            return EventSnapshotResponse(
                zone_id=zone_id,
                state="IDLE",
                duration_ms=0,
                raise_count=0,
                confidence=0.0,
            )
        return _snapshot_from_state(state, observed_at=observed_at)

    def active_requests(self, include_assigned: bool = True) -> list[EventSnapshotResponse]:
        active_states = {"ACTIVE_REQUEST"}
        if include_assigned:
            active_states.add("ASSIGNED")

        snapshots = [
            _snapshot_from_state(state)
            for state in self._states.values()
            if state.state in active_states
        ]
        return sorted(
            snapshots,
            key=lambda snap: (
                0 if snap.state == "ACTIVE_REQUEST" else 1,
                snap.active_since or snap.first_seen_at or datetime.max.replace(tzinfo=timezone.utc),
                snap.zone_id,
            ),
        )

    def summary(self, zone_ids: Iterable[str] | None = None) -> list[EventSnapshotResponse]:
        ordered_zone_ids = list(zone_ids or [])
        known_zone_ids = set(ordered_zone_ids)
        for zone_id in self._states.keys():
            if zone_id not in known_zone_ids:
                ordered_zone_ids.append(zone_id)
                known_zone_ids.add(zone_id)
        return [self.get_snapshot(zone_id) for zone_id in ordered_zone_ids]

    def reset(self, zone_id: str | None = None) -> None:
        if zone_id is None:
            self._states.clear()
            return
        self._states.pop(zone_id, None)

    def _get_or_create_state(self, zone_id: str) -> ZoneEventState:
        state = self._states.get(zone_id)
        if state is None:
            state = ZoneEventState(zone_id=zone_id)
            self._states[zone_id] = state
        return state

    def _progress_time_based_states(self, state: ZoneEventState, observed_at: datetime) -> None:
        if state.state == "COOLDOWN" and state.cooldown_until is not None:
            if observed_at >= state.cooldown_until:
                self._reset_to_idle(state, observed_at=observed_at)
            return

        if state.state == "SERVED":
            if state.cooldown_until is None:
                state.cooldown_until = observed_at + timedelta(seconds=self.cooldown_seconds)
            if observed_at >= state.cooldown_until:
                self._reset_to_idle(state, observed_at=observed_at)
            else:
                state.state = "COOLDOWN"

    def _reset_to_idle(self, state: ZoneEventState, observed_at: datetime) -> None:
        state.state = "IDLE"
        state.first_seen_at = None
        state.last_seen_at = observed_at
        state.active_since = None
        state.confidence = 0.0
        state.cooldown_until = None

    def _enter_cooldown(self, state: ZoneEventState, observed_at: datetime, confidence: float) -> None:
        state.state = "COOLDOWN"
        state.last_seen_at = observed_at
        state.confidence = confidence
        state.cooldown_until = observed_at + timedelta(seconds=self.cooldown_seconds)


def _snapshot_from_state(
    state: ZoneEventState,
    observed_at: datetime | None = None,
) -> EventSnapshotResponse:
    duration_ms = 0
    duration_end = _normalize_time(observed_at) if observed_at else state.last_seen_at
    if state.first_seen_at is not None and duration_end is not None:
        duration_ms = max(0, int((duration_end - state.first_seen_at).total_seconds() * 1000))

    return EventSnapshotResponse(
        zone_id=state.zone_id,
        state=state.state,
        raise_count=state.raise_count,
        first_seen_at=state.first_seen_at,
        last_seen_at=state.last_seen_at,
        active_since=state.active_since,
        duration_ms=duration_ms,
        confidence=state.confidence,
        last_event_id=state.last_event_id,
        cooldown_until=state.cooldown_until,
    )


def _duration_seconds(state: ZoneEventState) -> float:
    if state.first_seen_at is None or state.last_seen_at is None:
        return 0.0
    return max(0.0, (state.last_seen_at - state.first_seen_at).total_seconds())


def _build_event(
    zone_id: str,
    event_type: EventType,
    observed_at: datetime,
    raise_count: int,
) -> RaiseEventMetadata:
    return RaiseEventMetadata(
        zone_id=zone_id,
        event_type=event_type,
        observed_at=observed_at,
        raise_count=raise_count,
    )


def _normalize_time(value: datetime | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _normalize_confidence(value: float) -> float:
    return min(1.0, max(0.0, float(value)))
