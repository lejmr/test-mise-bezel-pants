from datetime import timedelta

import pytest

from admin_api.corrections import propose
from wxmodel import Variable

from .conftest import T0, hourly

T = Variable.TEMPERATURE


def test_flagged_value_is_interpolated_between_good_neighbours():
    obs = hourly([5.0, 6.0, 30.0, 8.0])
    (p,) = propose(obs, {(T0 + timedelta(hours=2), T)})
    assert (p.original, p.proposed) == (30.0, 7.0)


def test_two_flagged_in_a_row_use_the_same_neighbours():
    obs = hourly([4.0, 40.0, 41.0, 7.0])
    flagged = {(T0 + timedelta(hours=1), T), (T0 + timedelta(hours=2), T)}
    assert [p.proposed for p in propose(obs, flagged)] == [5.0, 6.0]


def test_at_the_end_the_trailing_mean_of_good_readings_is_used():
    obs = hourly([3.0, 4.0, 5.0, 50.0])
    (p,) = propose(obs, {(T0 + timedelta(hours=3), T)})
    assert p.proposed == pytest.approx(4.0)


def test_nothing_flagged_nothing_proposed():
    assert propose(hourly([1.0, 2.0]), set()) == []
