import pytest

from app.services.coordinate_mapper import CoordinateMapper


def test_maps_1920_1080_to_1280_720():
    result = CoordinateMapper.map_point(
        x=1343,
        y=449,
        source_width=1920,
        source_height=1080,
        target_width=1280,
        target_height=720,
    )

    assert result.mapped_x == pytest.approx(895.3333333333)
    assert result.mapped_y == pytest.approx(299.3333333333)
    assert result.scale_x == pytest.approx(2 / 3)
    assert result.scale_y == pytest.approx(2 / 3)
    assert result.coordinate_mapped is True


def test_same_coordinate_space_keeps_point():
    result = CoordinateMapper.map_point(
        x=1343,
        y=449,
        source_width=1920,
        source_height=1080,
        target_width=1920,
        target_height=1080,
    )

    assert result.mapped_x == 1343
    assert result.mapped_y == 449
    assert result.coordinate_mapped is False


def test_invalid_dimensions_raise_value_error():
    with pytest.raises(ValueError):
        CoordinateMapper.validate_dimensions(0, 1080)
    with pytest.raises(ValueError):
        CoordinateMapper.map_point(1, 1, 1920, -1, 1280, 720)


def test_clamp_true_limits_to_target_bounds():
    result = CoordinateMapper.map_point(
        x=3000,
        y=-20,
        source_width=1920,
        source_height=1080,
        target_width=1280,
        target_height=720,
        clamp=True,
    )

    assert result.mapped_x == 1280
    assert result.mapped_y == 0


def test_maybe_map_without_source_dimensions_keeps_point():
    result = CoordinateMapper.maybe_map_point_if_needed(
        x=150,
        y=160,
        source_width=None,
        source_height=None,
        target_width=1280,
        target_height=720,
    )

    assert result.mapped_x == 150
    assert result.mapped_y == 160
    assert result.source_width is None
    assert result.coordinate_mapped is False
