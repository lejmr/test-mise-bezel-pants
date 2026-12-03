from datetime import UTC, datetime

import pytest

from wxmodel import InvalidObservation, Observation, Variable, check, problems

T0 = datetime(2026, 11, 1, 10, tzinfo=UTC)


def obs(**values):
    return Observation("praha", T0, {Variable(k): v for k, v in values.items()})


def test_plausible_observation_passes_unchanged():
    o = obs(temp_c=4.5, humidity_pct=81, wind_ms=3.2, precip_mm=0)
    assert check(o) is o
    assert problems(o) == []


@pytest.mark.parametrize(
    ("values", "variable"),
    [
        ({"temp_c": 61}, Variable.TEMPERATURE),
        ({"temp_c": -95}, Variable.TEMPERATURE),
        ({"humidity_pct": 100.5}, Variable.HUMIDITY),
        ({"wind_ms": -0.1}, Variable.WIND_SPEED),
        ({"precip_mm": 600}, Variable.PRECIPITATION),
    ],
)
def test_value_outside_its_limits_is_a_problem(values, variable):
    (problem,) = problems(obs(**values))
    assert problem.variable is variable


def test_limits_are_inclusive():
    assert problems(obs(humidity_pct=0, temp_c=60)) == []


def test_missing_value_is_not_a_problem():
    assert problems(obs(temp_c=None)) == []


def test_nan_is_a_problem():
    (problem,) = problems(obs(wind_ms=float("nan")))
    assert problem.reason == "not a number"


def test_check_lists_every_problem():
    with pytest.raises(InvalidObservation) as err:
        check(obs(temp_c=99, humidity_pct=-3))
    assert {p.variable for p in err.value.problems} == {Variable.TEMPERATURE, Variable.HUMIDITY}
    assert "temp_c=99" in str(err.value)
