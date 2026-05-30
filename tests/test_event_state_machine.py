from datetime import datetime, timedelta, timezone

from app.services.event_state_machine import HandRaiseStateMachine


BASE_TIME = datetime(2026, 5, 23, 10, 0, tzinfo=timezone.utc)


def at(seconds: float) -> datetime:
    return BASE_TIME + timedelta(seconds=seconds)


def make_active(machine: HandRaiseStateMachine, zone_id: str = "seat-a1") -> None:
    machine.process_observation(zone_id, True, confidence=0.80, observed_at=at(0.0))
    machine.process_observation(zone_id, True, confidence=0.92, observed_at=at(1.5))


def test_false_observation_keeps_idle():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    result = machine.process_observation("seat-a1", False, confidence=0.20, observed_at=at(0.0))

    assert result.snapshot.state == "IDLE"
    assert result.snapshot.raise_count == 0
    assert result.snapshot.confidence == 0.2
    assert result.emitted_events == []


def test_true_observation_moves_idle_to_candidate():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    result = machine.process_observation("seat-a1", True, confidence=0.75, observed_at=at(0.0))

    assert result.snapshot.state == "CANDIDATE"
    assert result.snapshot.first_seen_at == at(0.0)
    assert result.snapshot.raise_count == 0
    assert [event.event_type for event in result.emitted_events] == ["raise_started"]


def test_true_under_confirmation_threshold_stays_candidate():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    machine.process_observation("seat-a1", True, confidence=0.70, observed_at=at(0.0))
    result = machine.process_observation("seat-a1", True, confidence=0.82, observed_at=at(1.4))

    assert result.snapshot.state == "CANDIDATE"
    assert result.snapshot.raise_count == 0
    assert result.emitted_events == []


def test_true_at_or_over_confirmation_threshold_becomes_active():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    machine.process_observation("seat-a1", True, confidence=0.70, observed_at=at(0.0))
    result = machine.process_observation("seat-a1", True, confidence=0.92, observed_at=at(1.5))

    assert result.snapshot.state == "ACTIVE_REQUEST"
    assert result.snapshot.raise_count == 1
    assert result.snapshot.duration_ms == 1500
    assert result.snapshot.active_since == at(1.5)
    assert [event.event_type for event in result.emitted_events] == ["raise_confirmed"]


def test_active_request_does_not_increment_repeatedly():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    make_active(machine)

    repeated = machine.process_observation("seat-a1", True, confidence=0.93, observed_at=at(2.0))
    assert repeated.snapshot.state == "ACTIVE_REQUEST"
    assert repeated.snapshot.raise_count == 1
    assert repeated.emitted_events == []


def test_candidate_false_resets_to_idle_without_active():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    machine.process_observation("seat-a1", True, confidence=0.70, observed_at=at(0.0))
    result = machine.process_observation("seat-a1", False, confidence=0.0, observed_at=at(0.8))

    assert result.snapshot.state == "IDLE"
    assert result.snapshot.raise_count == 0
    assert [event.event_type for event in result.emitted_events] == ["raise_cancelled"]


def test_active_false_enters_cooldown():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    make_active(machine)

    result = machine.process_observation("seat-a1", False, confidence=0.0, observed_at=at(2.0))
    assert result.snapshot.state == "COOLDOWN"
    assert result.snapshot.cooldown_until == at(3.0)
    assert [event.event_type for event in result.emitted_events] == ["raise_lowered"]


def test_cooldown_blocks_new_event_until_expiry():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    make_active(machine)
    machine.process_observation("seat-a1", False, confidence=0.0, observed_at=at(2.0))

    blocked = machine.process_observation("seat-a1", True, confidence=0.99, observed_at=at(2.5))
    resumed = machine.process_observation("seat-a1", True, confidence=0.99, observed_at=at(3.1))

    assert blocked.snapshot.state == "COOLDOWN"
    assert blocked.snapshot.raise_count == 1
    assert blocked.emitted_events == []
    assert resumed.snapshot.state == "CANDIDATE"
    assert resumed.snapshot.raise_count == 1
    assert [event.event_type for event in resumed.emitted_events] == ["raise_started"]


def test_different_zones_are_independent():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    machine.process_observation("seat-a1", True, confidence=0.8, observed_at=at(0.0))
    machine.process_observation("seat-a2", True, confidence=0.8, observed_at=at(0.2))

    seat_a1 = machine.process_observation("seat-a1", True, confidence=0.9, observed_at=at(1.5))
    seat_a2 = machine.process_observation("seat-a2", True, confidence=0.9, observed_at=at(1.0))

    assert seat_a1.snapshot.state == "ACTIVE_REQUEST"
    assert seat_a1.snapshot.raise_count == 1
    assert seat_a2.snapshot.state == "CANDIDATE"
    assert seat_a2.snapshot.raise_count == 0


def test_confidence_is_updated_on_each_observation():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    machine.process_observation("seat-a1", True, confidence=0.35, observed_at=at(0.0))
    updated = machine.process_observation("seat-a1", True, confidence=0.88, observed_at=at(0.7))

    assert updated.snapshot.confidence == 0.88


def test_assign_transition_from_active_request():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    make_active(machine)

    assigned = machine.assign("seat-a1", observed_at=at(1.8))

    assert assigned.snapshot.state == "ASSIGNED"
    assert assigned.snapshot.raise_count == 1
    assert [event.event_type for event in assigned.emitted_events] == ["request_assigned"]


def test_served_transition_then_cooldown_flow():
    machine = HandRaiseStateMachine(confirmation_seconds=1.5, cooldown_seconds=1.0)
    make_active(machine)
    machine.assign("seat-a1", observed_at=at(1.8))

    served = machine.mark_served("seat-a1", observed_at=at(2.0))
    cooldown = machine.process_observation("seat-a1", False, confidence=0.0, observed_at=at(2.2))
    idle = machine.process_observation("seat-a1", False, confidence=0.0, observed_at=at(3.1))

    assert served.snapshot.state == "SERVED"
    assert served.snapshot.cooldown_until == at(3.0)
    assert [event.event_type for event in served.emitted_events] == ["request_served"]
    assert cooldown.snapshot.state == "COOLDOWN"
    assert idle.snapshot.state == "IDLE"
