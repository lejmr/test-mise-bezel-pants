import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from wxconfig import load
from wxmodel import Observation, Station, Variable
from wxstore import Store

PRAHA = Station("praha", "Praha-Libuš", 50.008, 14.447, 302)
T0 = datetime(2026, 11, 1, 10, tzinfo=UTC)


@pytest.fixture
def store():
    s = Store.memory()
    s.put_station(PRAHA)
    yield s
    s.close()


def test_station_round_trip_and_update(store):
    store.put_station(Station("praha", "Praha", 50.0, 14.4, 300))
    assert store.stations() == [Station("praha", "Praha", 50.0, 14.4, 300)]


def test_observations_round_trip_oldest_first(store):
    later = Observation("praha", T0 + timedelta(hours=1), {Variable.TEMPERATURE: 5.0})
    first = Observation("praha", T0, {Variable.TEMPERATURE: 4.0, Variable.HUMIDITY: None})
    assert store.put_observations([later, first]) == 3
    assert store.observations("praha") == [first, later]


def test_same_station_time_and_variable_is_replaced(store):
    store.put_observations([Observation("praha", T0, {Variable.TEMPERATURE: 4.0})])
    store.put_observations([Observation("praha", T0, {Variable.TEMPERATURE: 4.5})])
    (obs,) = store.observations("praha")
    assert obs.get(Variable.TEMPERATURE) == 4.5


def test_observation_of_an_unknown_station_is_refused(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.put_observations([Observation("brno", T0, {Variable.TEMPERATURE: 1.0})])


def test_open_uses_the_configured_path(tmp_path):
    settings = load(env={"WX_DB_PATH": str(tmp_path / "wx.db")})
    s = Store.open(settings.database)
    s.put_station(PRAHA)
    s.close()
    assert (tmp_path / "wx.db").exists()
    assert Store.open(settings.database).stations() == [PRAHA]
