from datetime import UTC, datetime

from wxmodel import Variable

PRAHA = {"name": "Praha-Libuš", "latitude": 50.008, "longitude": 14.447, "elevation_m": 302}


def register(client, station_id="praha"):
    assert client.put(f"/stations/{station_id}", json=PRAHA).status_code == 204


def test_register_station_and_update_it(client, store):
    register(client)
    client.put("/stations/praha", json=PRAHA | {"name": "Praha"})
    (station,) = store.stations()
    assert station.name == "Praha"


def test_invalid_station_coordinates_are_rejected(client):
    assert client.put("/stations/x", json=PRAHA | {"latitude": 91}).status_code == 422


def test_batch_is_stored(client, store):
    register(client)
    body = {
        "station_id": "praha",
        "readings": [
            {"time": "2026-11-01T10:00:00Z", "temp_c": 4.5, "humidity_pct": 81},
            {"time": "2026-11-01T12:00:00+01:00", "temp_c": None},
        ],
    }
    response = client.post("/observations", json=body)
    assert response.status_code == 201
    assert response.json() == {"observations": 2, "values": 3}
    first, second = store.observations("praha")
    assert first.time == datetime(2026, 11, 1, 10, tzinfo=UTC)
    assert first.get(Variable.HUMIDITY) == 81
    assert second.time == datetime(2026, 11, 1, 11, tzinfo=UTC)
    assert second.get(Variable.TEMPERATURE) is None


def test_unknown_station_is_404(client):
    body = {"station_id": "nowhere", "readings": [{"time": "2026-11-01T10:00:00Z", "temp_c": 1}]}
    assert client.post("/observations", json=body).status_code == 404


def test_naive_time_and_empty_batch_are_rejected(client):
    register(client)
    naive = {"station_id": "praha", "readings": [{"time": "2026-11-01T10:00:00", "temp_c": 1}]}
    assert client.post("/observations", json=naive).status_code == 422
    assert client.post("/observations", json={"station_id": "praha", "readings": []}).status_code == 422


def test_implausible_value_rejects_the_whole_batch(client, store):
    register(client)
    body = {
        "station_id": "praha",
        "readings": [
            {"time": "2026-11-01T10:00:00Z", "temp_c": 4.5},
            {"time": "2026-11-01T11:00:00Z", "temp_c": 85, "humidity_pct": 120},
        ],
    }
    response = client.post("/observations", json=body)
    assert response.status_code == 422
    problems = response.json()["problems"]
    assert {(p["index"], p["variable"]) for p in problems} == {(1, "temp_c"), (1, "humidity_pct")}
    assert store.observations("praha") == []


def test_stats_count_values_per_station(client):
    register(client)
    register(client, "brno")
    body = {"station_id": "praha", "readings": [{"time": "2026-11-01T10:00:00Z", "temp_c": 1, "wind_ms": 2}]}
    client.post("/observations", json=body)
    stats = {s["station_id"]: s for s in client.get("/ingest/stats").json()}
    assert stats["praha"]["values"] == 2
    assert stats["praha"]["newest"].startswith("2026-11-01T10:00:00")
    assert stats["brno"] == {"station_id": "brno", "values": 0, "newest": None}


def test_batch_above_the_configured_limit_is_413(store, tmp_path):
    from fastapi.testclient import TestClient

    from ingest_api import create_app
    from wxconfig import load

    (tmp_path / "small.conf").write_text("ingest.max-batch = 2\n")
    small = TestClient(create_app(store, load("small", tmp_path, env={})))
    register(small)
    readings = [{"time": f"2026-11-01T1{i}:00:00Z", "temp_c": 1} for i in range(3)]
    assert small.post("/observations", json={"station_id": "praha", "readings": readings}).status_code == 413


def test_readings_from_the_future_reject_the_batch(store):
    from datetime import UTC, datetime

    from fastapi.testclient import TestClient

    from ingest_api import create_app
    from wxconfig import load

    now = datetime(2026, 11, 1, 10, tzinfo=UTC)
    client = TestClient(create_app(store, load(env={}), clock=lambda: now))
    register(client)
    ahead = {"station_id": "praha", "readings": [{"time": "2026-11-01T10:04:00Z", "temp_c": 1}]}
    assert client.post("/observations", json=ahead).status_code == 201
    future = {"station_id": "praha", "readings": [{"time": "2026-11-01T10:10:00Z", "temp_c": 1}]}
    response = client.post("/observations", json=future)
    assert response.status_code == 422
    assert response.json()["problems"][0]["reason"] == "in the future"
