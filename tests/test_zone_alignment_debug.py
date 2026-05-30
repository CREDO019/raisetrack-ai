from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


_ROOT_DIR = Path(__file__).parent.parent
_SCRIPTS_DIR = _ROOT_DIR / "scripts"
for path in (_ROOT_DIR, _SCRIPTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import zone_alignment_debug as alignment  # noqa: E402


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


def test_cli_parse():
    args = alignment.build_parser().parse_args(
        [
            "--x",
            "1343",
            "--y",
            "449",
            "--frame-width",
            "1920",
            "--frame-height",
            "1080",
            "--zone-width",
            "1280",
            "--zone-height",
            "720",
        ]
    )

    assert args.x == 1343
    assert args.y == 449
    assert args.base_url is None


def test_mapped_point_correct_without_network(monkeypatch):
    called = False

    def fail_hit_test(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("network should not be called without base_url")

    monkeypatch.setattr(alignment, "_hit_test", fail_hit_test)
    result = alignment.run_alignment_debug(
        x=1343,
        y=449,
        frame_width=1920,
        frame_height=1080,
        zone_width=1280,
        zone_height=720,
    )

    assert result.mapped_x == pytest.approx(895.3333333333)
    assert result.mapped_y == pytest.approx(299.3333333333)
    assert result.scale_x == pytest.approx(2 / 3)
    assert result.scale_y == pytest.approx(2 / 3)
    assert result.coordinate_mapped is True
    assert result.hit_test is None
    assert called is False


def test_json_output_parseable_and_metadata_only(capsys):
    result = alignment.run_alignment_debug(
        x=1343,
        y=449,
        frame_width=1920,
        frame_height=1080,
        zone_width=1280,
        zone_height=720,
    )
    alignment.print_result(result, json_output=True)

    payload = json.loads(capsys.readouterr().out)
    assert payload["mapped_x"] == pytest.approx(895.3333333333)
    _assert_no_forbidden_keys(payload)


def test_base_url_uses_mapped_hit_test(monkeypatch):
    calls: list[tuple[str, float, float]] = []

    def fake_hit_test(base_url, x, y):
        calls.append((base_url, x, y))
        return {"hit": True, "zone_id": "seat-a1"}

    monkeypatch.setattr(alignment, "_hit_test", fake_hit_test)
    result = alignment.run_alignment_debug(
        x=1343,
        y=449,
        frame_width=1920,
        frame_height=1080,
        zone_width=1280,
        zone_height=720,
        base_url="http://127.0.0.1:8000",
    )

    assert calls == [("http://127.0.0.1:8000", pytest.approx(895.3333333333), pytest.approx(299.3333333333))]
    assert result.hit_test == {"hit": True, "zone_id": "seat-a1"}


def test_script_does_not_display_or_write_files():
    text = Path("scripts/zone_alignment_debug.py").read_text(encoding="utf-8")

    assert ".imshow" not in text
    assert ".imwrite" not in text
    assert "write_text" not in text
    assert "write_bytes" not in text
