from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from admin_api import create_app
from wxconfig import load
from wxmodel import Observation, Station, Variable
from wxstore import Store

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def hourly(temps, station="praha"):
    return [Observation(station, T0 + timedelta(hours=i), {Variable.TEMPERATURE: t}) for i, t in enumerate(temps)]


@pytest.fixture
def store():
    s = Store.memory()
    s.put_station(Station("praha", "Praha-Libuš", 50.008, 14.447, 302))
    yield s
    s.close()


TOKEN = "t0ken"


@pytest.fixture
def client(store):
    c = TestClient(create_app(store, load(env={"WX_ADMIN_TOKEN": TOKEN})))
    c.headers["authorization"] = f"Bearer {TOKEN}"
    return c
