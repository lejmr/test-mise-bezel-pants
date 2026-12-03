from simulator import STATIONS, Faults, generate, observations_csv, stations_csv

from .conftest import T0

CSV = {"content-type": "text/csv"}


def test_stations_uploading_csv_files_go_through_the_same_flow(apps):
    ingest, admin, data = apps
    assert ingest.post("/stations.csv", content=stations_csv(STATIONS), headers=CSV).json() == {"stations": 3}
    generated = generate(T0, hours=24, seed=4, faults=Faults(spike_rate=0.02))
    for station_id, observations in generated.items():
        response = ingest.post(
            f"/stations/{station_id}/observations.csv", content=observations_csv(observations), headers=CSV
        )
        assert response.status_code == 201, response.text

    summary = {s["station_id"]: s for s in admin.post("/qc").json()}
    assert {sid: s["checked"] for sid, s in summary.items()} == {"brno": 72, "praha": 72, "snezka": 72}
    assert sum(s["flagged"] for s in summary.values()) > 0

    listed = {s["id"]: s["values"] for s in data.get("/stations").json()}
    assert listed == {"brno": 288, "praha": 288, "snezka": 288}
