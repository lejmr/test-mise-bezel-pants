from fastapi.testclient import TestClient

from data_api.app import app

client = TestClient(app)


def test_stations():
    assert client.get("/stations").json() == ["Praha"]


def test_dew_points():
    assert client.get("/stations/Praha/dew-points").json() == [10.0]
