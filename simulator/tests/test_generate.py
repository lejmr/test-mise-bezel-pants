import itertools
from datetime import UTC, datetime, timedelta

import pytest

from simulator import Faults, generate
from wxmodel import Variable, problems

T0 = datetime(2026, 11, 1, tzinfo=UTC)
T = Variable.TEMPERATURE


def test_every_station_gets_a_reading_per_step():
    data = generate(T0, hours=24)
    assert set(data) == {"praha", "brno", "snezka"}
    assert all(len(obs) == 72 for obs in data.values())
    assert data["praha"][1].time - data["praha"][0].time == timedelta(minutes=20)


def test_the_same_seed_gives_the_same_data():
    assert generate(T0, 6, seed=7) == generate(T0, 6, seed=7)
    assert generate(T0, 6, seed=7) != generate(T0, 6, seed=8)


def test_clean_data_is_plausible_and_mountains_are_colder():
    data = generate(T0, hours=48)
    assert all(problems(o) == [] for obs in data.values() for o in obs)
    mean = {sid: sum(o.get(T) or 0 for o in obs) / len(obs) for sid, obs in data.items()}
    assert mean["snezka"] < mean["praha"] - 5


def test_spikes_are_injected_at_the_given_rate():
    clean = generate(T0, 48, seed=3)["praha"]
    spiky = generate(T0, 48, seed=3, faults=Faults(spike_rate=0.05))["praha"]
    jumps = sum(abs((a.get(T) or 0) - (b.get(T) or 0)) >= 14 for a, b in zip(clean, spiky, strict=True))
    assert 2 <= jumps <= 15


def test_a_flatline_repeats_one_value():
    data = generate(T0, 48, seed=5, faults=Faults(flatlines=1, flatline_hours=8))["praha"]
    runs, run = [], 1
    for a, b in itertools.pairwise(data):
        run = run + 1 if a.get(T) == b.get(T) else 1
        runs.append(run)
    assert max(runs) >= 24


def test_start_must_be_aware():
    with pytest.raises(ValueError):
        generate(datetime(2026, 11, 1), 1)
