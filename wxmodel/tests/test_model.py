from datetime import UTC, datetime, timedelta, timezone

import pytest

from wxmodel import Observation, Station, Variable

PRAHA = {"id": "praha", "name": "Praha-Libuš", "latitude": 50.008, "longitude": 14.447, "elevation_m": 302}


def test_station_round_trips_through_a_dict():
    station = Station.from_dict(PRAHA)
    assert station.elevation_m == 302.0
    assert Station.from_dict(station.to_dict()) == station


def test_station_rejects_a_missing_field():
    with pytest.raises(KeyError):
        Station.from_dict({k: v for k, v in PRAHA.items() if k != "latitude"})


def test_observation_parses_iso_time_with_z_as_utc():
    obs = Observation.from_dict({"station_id": "praha", "time": "2026-11-01T10:00:00Z", "temp_c": 4.5})
    assert obs.time == datetime(2026, 11, 1, 10, tzinfo=UTC)
    assert obs.get(Variable.TEMPERATURE) == 4.5


def test_observation_converts_an_offset_to_utc():
    obs = Observation.from_dict({"station_id": "praha", "time": "2026-11-01T11:00:00+01:00", "temp_c": 1})
    assert obs.time == datetime(2026, 11, 1, 10, tzinfo=UTC)


def test_observation_keeps_an_explicit_null_and_omits_an_absent_variable():
    obs = Observation.from_dict({"station_id": "praha", "time": "2026-11-01T10:00:00Z", "temp_c": None})
    assert Variable.TEMPERATURE in obs.values
    assert obs.get(Variable.TEMPERATURE) is None
    assert Variable.WIND_SPEED not in obs.values


def test_observation_round_trips_through_a_dict():
    obs = Observation(
        "praha", datetime(2026, 11, 1, 10, tzinfo=UTC), {Variable.HUMIDITY: 81.0, Variable.WIND_SPEED: 3.2}
    )
    assert Observation.from_dict(obs.to_dict()) == obs


def test_observation_requires_an_aware_time():
    with pytest.raises(ValueError, match="timezone-aware"):
        Observation("praha", datetime(2026, 11, 1, 10), {})


def test_to_dict_writes_utc():
    local = datetime(2026, 11, 1, 12, tzinfo=timezone(timedelta(hours=2)))
    assert Observation("praha", local).to_dict()["time"] == "2026-11-01T10:00:00+00:00"


@pytest.mark.parametrize(("variable", "unit"), [(Variable.TEMPERATURE, "°C"), (Variable.PRECIPITATION, "mm")])
def test_variable_names_its_unit(variable, unit):
    assert variable.unit == unit
