from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from admin_api import create_app
from wxconfig import load
from wxdb import Store
from wxmodel import Observation, Station, Variable

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def hourly(temps, station="praha"):
    return [Observation(station, T0 + timedelta(hours=i), {Variable.TEMPERATURE: t}) for i, t in enumerate(temps)]


@pytest.fixture
def store():
    s = Store.memory()
    s.put_station(Station("praha", "Praha-Libuš", 50.008, 14.447, 302))
    yield s
    s.close()


@pytest.fixture
def client(store):
    return TestClient(create_app(store, load(env={})))
