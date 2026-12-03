def test_healthz_counts_stations(client):
    assert client.get("/healthz").json() == {"status": "ok", "stations": 0}
