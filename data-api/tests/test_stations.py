def test_stations_are_listed_by_id(client):
    assert [s["id"] for s in client.get("/stations").json()] == ["brno", "praha"]


def test_one_station(client):
    assert client.get("/stations/praha").json()["elevation_m"] == 302


def test_unknown_station_is_404(client):
    assert client.get("/stations/nowhere").status_code == 404
