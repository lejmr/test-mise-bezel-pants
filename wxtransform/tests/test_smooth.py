from datetime import UTC, datetime, timedelta

import pytest

from wxmodel import Observation, Variable
from wxtransform import smooth

T = Variable.TEMPERATURE


def series(*temps, station="praha"):
    t0 = datetime(2026, 11, 1, tzinfo=UTC)
    return [Observation(station, t0 + timedelta(hours=i), {T: v}) for i, v in enumerate(temps)]


def test_trailing_average_over_three_readings():
    assert smooth(series(1, 2, 3, 4, 5), T, 3) == [1, 1.5, 2, 3, 4]


def test_missing_values_stay_missing_and_are_skipped():
    assert smooth(series(2, None, 4), T, 2) == [2, None, 3]


def test_all_missing():
    assert smooth(series(None, None), T, 3) == [None, None]


def test_one_station_at_a_time():
    with pytest.raises(ValueError, match="one station"):
        smooth(series(1) + series(2, station="brno"), T, 2)


def test_window_must_be_positive():
    with pytest.raises(ValueError):
        smooth(series(1, 2), T, 0)
