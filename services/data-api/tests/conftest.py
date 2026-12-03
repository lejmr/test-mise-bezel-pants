from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from data_api import create_app
from wxconfig import load
from wxmodel import Observation, Station, Variable
from wxstore import Store

T0 = datetime(2026, 11, 1, tzinfo=UTC)


@pytest.fixture
def store():
    s = Store.memory()
    s.put_station(Station("praha", "Praha-Libuš", 50.008, 14.447, 302))
    s.put_station(Station("brno", "Brno-Tuřany", 49.153, 16.689, 241))
    s.put_observations(
        Observation("praha", T0 + timedelta(minutes=20 * i), {Variable.TEMPERATURE: float(i), Variable.HUMIDITY: 80.0})
        for i in range(72)
    )
    yield s
    s.close()


@pytest.fixture
def client(store):
    return TestClient(create_app(store, load(env={})))
