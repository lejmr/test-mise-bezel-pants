from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from wxmodel import Observation, Variable
from wxtransform import daily, resample

T, H, P = Variable.TEMPERATURE, Variable.HUMIDITY, Variable.PRECIPITATION


def at(hour, minute=0, day=1, **values):
    vals = {Variable(k): v for k, v in values.items()}
    return Observation("praha", datetime(2026, 11, day, hour, minute, tzinfo=UTC), vals)


def test_resample_averages_states_and_sums_precipitation():
    out = resample([at(10, 0, temp_c=4, precip_mm=0.2), at(10, 20, temp_c=6, precip_mm=0.3), at(11, 5, temp_c=1)])
    assert [o.time.hour for o in out] == [10, 11]
    assert out[0].get(T) == 5
    assert out[0].get(P) == pytest.approx(0.5)
    assert out[1].get(T) == 1


def test_resample_skips_missing_values():
    (out,) = resample([at(10, temp_c=None, humidity_pct=80), at(10, 30, temp_c=3)])
    assert out.get(T) == 3
    assert out.get(H) == 80


def test_resample_keeps_stations_apart():
    other = Observation("brno", datetime(2026, 11, 1, 10, tzinfo=UTC), {T: 9.0})
    assert {o.station_id for o in resample([at(10, temp_c=1), other])} == {"praha", "brno"}


def test_resample_to_ten_minutes():
    out = resample([at(10, 1, temp_c=1), at(10, 9, temp_c=3), at(10, 11, temp_c=5)], timedelta(minutes=10))
    assert [(o.time.minute, o.get(T)) for o in out] == [(0, 2), (10, 5)]


def test_resample_rejects_a_non_positive_step():
    with pytest.raises(ValueError):
        resample([], timedelta(0))


def test_daily_statistics_per_variable():
    stats = daily([at(0, temp_c=-2, precip_mm=1), at(12, temp_c=6, precip_mm=2.5), at(23, temp_c=2)])
    by_var = {s.variable: s for s in stats}
    assert (by_var[T].minimum, by_var[T].maximum, by_var[T].mean, by_var[T].count) == (-2, 6, 2, 3)
    assert by_var[T].total is None
    assert by_var[P].total == pytest.approx(3.5)


def test_daily_uses_the_local_day_of_the_time_zone():
    cet = timezone(timedelta(hours=1))
    stats = daily([at(22, 30, temp_c=1), at(23, 30, temp_c=3)], tz=cet)
    assert [(s.day, s.count) for s in stats] == [(date(2026, 11, 1), 1), (date(2026, 11, 2), 1)]
