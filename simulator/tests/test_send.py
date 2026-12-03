from datetime import UTC, datetime

from simulator import STATIONS, generate, send


def test_registers_then_sends_batches():
    calls = []
    data = generate(datetime(2026, 11, 1, tzinfo=UTC), hours=24)
    sent = send("http://ingest/", STATIONS[:1], data, batch=50, post=lambda m, u, b: calls.append((m, u, b)) or 201)
    assert sent == 72
    assert [(m, u) for m, u, _ in calls] == [
        ("PUT", "http://ingest/stations/praha"),
        ("POST", "http://ingest/observations"),
        ("POST", "http://ingest/observations"),
    ]
    register, first, second = (b for _, _, b in calls)
    assert register == {"name": "Praha-Libuš", "latitude": 50.008, "longitude": 14.447, "elevation_m": 302}
    assert (len(first["readings"]), len(second["readings"])) == (50, 22)
    assert set(first["readings"][0]) == {"time", "temp_c", "humidity_pct", "wind_ms", "precip_mm"}
