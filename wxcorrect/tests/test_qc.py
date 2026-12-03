from wxconfig import load
from wxcorrect import Kind, run_qc
from wxmodel import Variable

from .conftest import hourly

QC = load(env={}).qc
STEADY = [5.0, 5.4, 5.1, 5.6, 5.2, 5.5, 5.3, 5.7, 5.2, 5.6, 5.4, 5.8, 5.3]


def test_steady_series_has_no_flags():
    assert run_qc(hourly(STEADY), QC) == []


def test_a_jump_is_a_step_and_a_spike():
    temps = [*STEADY[:6], 21.0, *STEADY[7:]]
    (flag, back) = run_qc(hourly(temps), QC)
    assert flag.value == 21.0
    assert set(flag.kinds) == {Kind.STEP, Kind.SPIKE}
    assert back.kinds == (Kind.STEP,)  # the return to normal is a step too


def test_stuck_sensor_is_a_flatline():
    flags = run_qc(hourly([4.0, 4.5] + [3.0] * 8 + [4.2]), QC)
    assert {f.time.hour for f in flags if Kind.FLATLINE in f.kinds} == set(range(2, 10))


def test_missing_values_are_not_flagged():
    temps = [5.0, None, 5.2, None, 5.1]
    assert all(f.variable is not Variable.TEMPERATURE or f.value is not None for f in run_qc(hourly(temps), QC))


def test_no_observations_no_flags():
    assert run_qc([], QC) == []


def test_a_value_outside_the_climate_is_a_range_flag():
    flags = run_qc(hourly([*STEADY[:3], -45.0, *STEADY[4:]]), QC)
    assert Kind.RANGE in flags[0].kinds
