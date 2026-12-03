from wxmodel import Variable

PRAHA = {"name": "Praha", "latitude": 50.0, "longitude": 14.4, "elevation_m": 300}
CSV = "time,temp_c,humidity_pct\n2026-11-01T10:00:00Z,4.5,81\n2026-11-01T11:00:00Z,,80\n"


def post(client, text, station="praha"):
    return client.post(f"/stations/{station}/observations.csv", content=text, headers={"content-type": "text/csv"})


def test_csv_batch_is_stored_with_empty_cells_as_null(client, store):
    client.put("/stations/praha", json=PRAHA)
    response = post(client, CSV)
    assert response.status_code == 201
    assert response.json() == {"observations": 2, "values": 4}
    _, second = store.observations("praha")
    assert second.get(Variable.TEMPERATURE) is None


def test_csv_with_a_bad_number_is_422(client):
    client.put("/stations/praha", json=PRAHA)
    assert post(client, "time,temp_c\n2026-11-01T10:00:00Z,warm\n").status_code == 422


def test_csv_goes_through_the_same_checks(client):
    client.put("/stations/praha", json=PRAHA)
    assert post(client, "time,temp_c\n2026-11-01T10:00:00Z,99\n").status_code == 422
    assert post(client, CSV, station="nowhere").status_code == 404
