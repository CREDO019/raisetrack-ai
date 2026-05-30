import json

import pytest

from app.services.zone_service import ZoneLoadError, ZoneService


def write_zone_file(tmp_path, zones, *, width=1280, height=720):
    path = tmp_path / "zones.json"
    payload = {
        "venue_id": "test-room-001",
        "venue_name": "Test Room",
        "camera_id": "cam-test-001",
        "coordinate_space": {"type": "image_pixel", "width": width, "height": height},
        "zones": zones,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def zone(zone_id, zone_type, polygon, label=None):
    return {
        "zone_id": zone_id,
        "label": label or zone_id.upper(),
        "type": zone_type,
        "polygon": polygon,
        "metadata": {},
    }


def test_valid_zone_file_loads(tmp_path):
    service = ZoneService.from_file(
        write_zone_file(
            tmp_path=tmp_path,
            zones=[zone("seat-a1", "seat", [[0, 0], [10, 0], [10, 10], [0, 10]])],
        )
    )
    assert service.venue_id == "test-room-001"
    assert len(service.list_zones()) == 1


def test_zone_id_must_be_unique(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[
            zone("seat-a1", "seat", [[0, 0], [10, 0], [10, 10], [0, 10]]),
            zone("seat-a1", "row", [[20, 0], [30, 0], [30, 10], [20, 10]]),
        ],
    )
    with pytest.raises(ZoneLoadError):
        ZoneService.from_file(path)


def test_invalid_polygon_with_two_points(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [10, 0]])],
    )
    with pytest.raises(ZoneLoadError):
        ZoneService.from_file(path)


def test_negative_coordinate_is_rejected(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[-1, 0], [10, 0], [10, 10], [0, 10]])],
    )
    with pytest.raises(ZoneLoadError):
        ZoneService.from_file(path)


def test_point_inside_seat(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)

    match = service.point_in_zone(50, 50)
    assert match.zone is not None
    assert match.zone.zone_id == "seat-a1"


def test_point_outside_all_zones(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)
    match = service.point_in_zone(300, 300)

    assert match.zone is None
    assert match.matched_zone_ids == []


def test_point_on_edge_is_inside(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)
    match = service.point_in_zone(100, 50)

    assert match.zone is not None
    assert match.zone.zone_id == "seat-a1"


def test_point_on_vertex_is_inside(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)
    match = service.point_in_zone(0, 0)

    assert match.zone is not None
    assert match.zone.zone_id == "seat-a1"


def test_ignore_zone_excluded_by_default(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("ignore-stage", "ignore", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)
    match = service.point_in_zone(50, 50)

    assert match.zone is None


def test_ignore_zone_included_when_requested(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("ignore-stage", "ignore", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)
    match = service.point_in_zone(50, 50, include_ignore_zones=True)

    assert match.zone is not None
    assert match.zone.zone_id == "ignore-stage"


def test_overlapping_zones_apply_type_priority(tmp_path):
    polygon = [[0, 0], [100, 0], [100, 100], [0, 100]]
    path = write_zone_file(
        tmp_path,
        zones=[
            zone("ignore-stage", "ignore", polygon),
            zone("block-a", "block", polygon),
            zone("row-a", "row", polygon),
            zone("seat-a1", "seat", polygon),
        ],
    )
    service = ZoneService.from_file(path)
    match = service.point_in_zone(50, 50, include_ignore_zones=True)

    assert match.zone is not None
    assert match.zone.zone_id == "seat-a1"
    assert match.multiple_matches is True
    assert match.matched_zone_ids[0] == "seat-a1"


def test_get_zone_not_found_returns_none(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)
    assert service.get_zone("missing-zone") is None


def test_reload_success_after_file_change(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)

    write_zone_file(
        tmp_path,
        zones=[zone("seat-b1", "seat", [[200, 0], [300, 0], [300, 100], [200, 100]])],
    )
    service.reload()

    assert service.get_zone("seat-a1") is None
    assert service.get_zone("seat-b1") is not None


def test_reload_raises_controlled_error_for_missing_file(tmp_path):
    path = write_zone_file(
        tmp_path,
        zones=[zone("seat-a1", "seat", [[0, 0], [100, 0], [100, 100], [0, 100]])],
    )
    service = ZoneService.from_file(path)

    path.unlink()
    with pytest.raises(ZoneLoadError):
        service.reload()
