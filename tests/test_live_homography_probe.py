from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import live_homography_probe as lhp  # noqa: E402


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


def test_live_probe_text_output_and_mapping(capsys) -> None:
    result = lhp.run_live_homography_probe(
        calibration_path=Path("configs/calibration.homography.example.json"),
        zones_path=Path("app/data/zones.live_test.example.json"),
        x=1343,
        y=449,
        enable_homography=True,
    )
    lhp.print_result(result)

    output = capsys.readouterr().out
    assert "LIVE HOMOGRAPHY PROBE COMPLETE" in output
    assert "mapping_method:" in output
    assert result.homography_mapped_x == pytest.approx(895.3333, abs=0.1)
    assert result.homography_mapped_y == pytest.approx(299.3333, abs=0.1)
    assert result.zone_hit is True
    assert result.zone_id == "live-test-zone"


def test_live_probe_json_output_parseable(capsys) -> None:
    result = lhp.run_live_homography_probe(
        calibration_path=Path("configs/calibration.homography.example.json"),
        zones_path=Path("app/data/zones.live_test.example.json"),
        x=1343,
        y=449,
        enable_homography=True,
    )
    lhp.print_result(result, json_output=True)

    payload = json.loads(capsys.readouterr().out)
    assert payload["mapping_method"] in {"identity", "scale", "homography"}
    assert payload["homography_mapped_x"] == pytest.approx(895.3333, abs=0.1)
    assert payload["homography_mapped_y"] == pytest.approx(299.3333, abs=0.1)
    _assert_no_forbidden_keys(payload)


def test_live_probe_parser_defaults() -> None:
    args = lhp.build_parser().parse_args(["--x", "1343", "--y", "449"])
    assert args.calibration == "configs/calibration.homography.example.json"
    assert args.zones == "app/data/zones.live_test.example.json"
    assert args.x == 1343
    assert args.y == 449
