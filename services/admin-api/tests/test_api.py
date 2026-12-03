from .conftest import hourly


def test_qc_report_over_stored_observations(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    report = client.post("/qc/praha").json()
    assert report["checked"] == 13
    assert [(f["time"][11:13], f["kinds"]) for f in report["flags"]] == [("06", ["step", "spike"]), ("07", ["step"])]


def test_qc_of_an_unknown_station_is_404(client):
    assert client.post("/qc/brno").status_code == 404


def test_qc_run_stores_its_flags(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    flags = client.get("/flags", params={"station_id": "praha"}).json()
    assert [(f["station_id"], f["time"][11:13]) for f in flags] == [("praha", "06"), ("praha", "07")]
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.3, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    assert client.get("/flags").json() == []


def test_proposals_from_stored_flags_are_pending_once(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    assert client.post("/corrections/propose/praha").json() == {"station_id": "praha", "proposed": 2}
    assert client.post("/corrections/propose/praha").json()["proposed"] == 0
    pending = client.get("/corrections", params={"status": "pending"}).json()
    assert [(c["time"][11:13], c["original"]) for c in pending] == [("06", 25.0), ("07", 5.2)]


def test_approve_and_reject_once(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    client.post("/corrections/propose/praha")
    first, second = client.get("/corrections").json()
    assert client.post(f"/corrections/{first['id']}/approve").json()["status"] == "approved"
    assert client.post(f"/corrections/{second['id']}/reject").json()["status"] == "rejected"
    assert client.post(f"/corrections/{first['id']}/reject").status_code == 409
    assert [a for _, a, _ in store.audit()] == ["approved", "rejected"]


def test_queue_puts_the_most_severe_first(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    client.post("/corrections/propose/praha")
    queue = client.get("/corrections/queue").json()
    assert [(q["time"][11:13], q["kinds"]) for q in queue] == [("06", ["spike", "step"]), ("07", ["step"])]
    assert queue[0]["severity"] > queue[1]["severity"]


def test_audit_newest_first(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    client.post("/corrections/propose/praha")
    first, second = client.get("/corrections").json()
    client.post(f"/corrections/{first['id']}/approve")
    client.post(f"/corrections/{second['id']}/reject")
    assert [(e["correction_id"], e["action"]) for e in client.get("/audit").json()] == [
        (second["id"], "rejected"),
        (first["id"], "approved"),
    ]


def test_qc_of_every_station(client, store):
    from wxmodel import Station

    store.put_station(Station("brno", "Brno", 49.2, 16.6, 240))
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    assert client.post("/qc").json() == [
        {"station_id": "brno", "checked": 0, "flagged": 0},
        {"station_id": "praha", "checked": 13, "flagged": 2},
    ]


def test_approve_all_spikes_of_a_station(client, store):
    store.put_observations(hourly([5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]))
    client.post("/qc/praha")
    client.post("/corrections/propose/praha")
    assert client.post("/corrections/approve-all", params={"station_id": "praha", "kind": "spike"}).json() == {
        "approved": 1
    }
    assert [c["status"] for c in client.get("/corrections").json()] == ["approved", "pending"]
    assert client.post("/corrections/approve-all", params={"station_id": "praha"}).json() == {"approved": 1}
