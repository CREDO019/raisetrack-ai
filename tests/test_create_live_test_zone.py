from __future__ import annotations

import json
import sys
from pathlib import Path


_ROOT_DIR = Path(__file__).parent.parent
_SCRIPTS_DIR = _ROOT_DIR / "scripts"
for path in (_ROOT_DIR, _SCRIPTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from app.services.zone_service import ZoneService  # noqa: E402
import create_live_test_zone as live_zone  # noqa: E402


FORBIDDEN_KEYS = {"frame", "image", "video", "base64"}


def _assert_no_forbidden_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            assert key not in FORBIDDEN_KEYS
            _assert_no_forbidden_keys(nested)
        return
    if isinstance(value, list):
        for item in value:
            _assert_no_forbidden_keys(item)


def test_build_zone_file_contains_default_live_test_zone():
    data = live_zone.build_zone_file(
        live_zone.LiveZoneConfig(
            output=Path("unused.json"),
            width=1920,
            height=1080,
            zone_id="live-test-zone",
            label="Live Test Zone",
            left=550,
            top=120,
            right=1780,
            bottom=820,
        )
    )

    assert data["coordinate_space"]["width"] == 1920
    assert data["coordinate_space"]["height"] == 1080
    assert data["zones"][0]["zone_id"] == "live-test-zone"
    assert data["zones"][0]["polygon"] == [[550, 120], [1780, 120], [1780, 820], [550, 820]]
    assert data["zones"][0]["metadata"]["note"] == "wide_demo_zone_not_final_seating_map"
    assert data["zones"][0]["metadata"]["recommended_camera"] == "iphone_continuity_or_webcam"
    assert len(data["zones"][0]["polygon"]) >= 3
    _assert_no_forbidden_keys(data)


def test_write_live_zone_file_and_hit_test_default_point(tmp_path):
    output = tmp_path / "zones.live_test.example.json"
    live_zone.write_live_test_zone(
        live_zone.LiveZoneConfig(
            output=output,
            width=1920,
            height=1080,
            zone_id="live-test-zone",
            label="Live Test Zone",
            left=550,
            top=120,
            right=1780,
            bottom=820,
        )
    )

    assert output.exists()
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["zones"][0]["type"] == "seat"

    service = ZoneService.from_file(output)
    points = [
        (749, 321),
        (728, 570),
        (695, 287),
        (1343, 449),
        (1438, 478),
        (1586, 220),
        (1565, 176),
        (1382, 236),
    ]
    for x, y in points:
        match = service.point_in_zone(x, y)
        assert match.zone is not None
        assert match.zone.zone_id == "live-test-zone"


def test_cli_parse_defaults():
    args = live_zone.build_parser().parse_args(
        ["--output", "app/data/zones.live_test.example.json", "--width", "1920", "--height", "1080"]
    )

    assert args.zone_id == "live-test-zone"
    assert args.left == 550
    assert args.top == 120
    assert args.right == 1780
    assert args.bottom == 820


def test_invalid_box_rejected(tmp_path):
    output = tmp_path / "bad.json"
    config = live_zone.LiveZoneConfig(
        output=output,
        width=1920,
        height=1080,
        zone_id="live-test-zone",
        label="Live Test Zone",
        left=1700,
        top=250,
        right=900,
        bottom=700,
    )

    try:
        live_zone.build_zone_file(config)
    except ValueError as exc:
        assert "left/right" in str(exc)
    else:
        raise AssertionError("invalid box should fail")
