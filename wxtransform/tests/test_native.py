import pytest

from wxtransform import _native, dew_point, heat_index, relative_humidity, sea_level_pressure


def test_dew_point_reference():
    assert dew_point(25, 60) == pytest.approx(16.69, abs=0.05)


def test_heat_index_is_the_temperature_when_cool():
    assert heat_index(15, 50) == 15


def test_relative_humidity_inverts_dew_point():
    assert relative_humidity(25, dew_point(25, 60)) == pytest.approx(60)


def test_sea_level_pressure_of_a_station_at_500_m():
    assert sea_level_pressure(955.0, 500, 10) == pytest.approx(1014.1, abs=0.5)


def test_invalid_argument_raises():
    with pytest.raises(ValueError, match="dew_point"):
        dew_point(20, 0)


def test_moving_average_and_summary():
    assert _native.moving_average([1, 2, 3, 4, 5], 3) == [1, 1.5, 2, 3, 4]
    assert _native.summary([3, -1, 4, 1, 5]) == pytest.approx((-1, 5, 2.4))


def test_wind_mean_of_opposite_directions_near_north():
    speed, direction = _native.wind_mean([5, 5], [350, 10])
    assert min(direction, 360 - direction) == pytest.approx(0, abs=1e-9)
    assert speed == pytest.approx(4.924, abs=1e-3)


def test_wind_mean_needs_matching_lengths():
    with pytest.raises(ValueError, match="as many"):
        _native.wind_mean([1, 2], [3])


def test_precip_intensity():
    from wxtransform import precip_intensity

    assert [precip_intensity(x) for x in (0, 1, 5, 20, 80)] == ["none", "light", "moderate", "heavy", "violent"]
    with pytest.raises(ValueError):
        precip_intensity(-1)
