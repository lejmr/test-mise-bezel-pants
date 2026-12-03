def test_stations_are_listed_by_id(client):
    assert [s["id"] for s in client.get("/stations").json()] == ["brno", "praha"]


def test_one_station(client):
    assert client.get("/stations/praha").json()["elevation_m"] == 302


def test_unknown_station_is_404(client):
    assert client.get("/stations/nowhere").status_code == 404


def test_cors_allows_the_configured_origin_only(client):
    ok = client.get("/stations", headers={"origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    other = client.get("/stations", headers={"origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers
