from .conftest import hourly


def test_qc_report_over_stored_observations(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    report = client.post("/qc/praha").json()
    assert report["checked"] == 13
    assert [(f["time"][11:13], f["kinds"]) for f in report["flags"]] == [("06", ["step", "spike"]), ("07", ["step"])]


def test_qc_of_an_unknown_station_is_404(client):
    assert client.post("/qc/brno").status_code == 404
