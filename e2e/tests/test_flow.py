from simulator import STATIONS, Faults, generate, send

from .conftest import T0


def test_spike_is_flagged_corrected_and_served_corrected(apps, post):
    _, admin, data = apps
    observations = generate(T0, hours=24, seed=11, faults=Faults(spike_rate=0.03))
    assert send("http://ingest", STATIONS[:1], observations, post=post) == 72

    report = admin.post("/qc/praha").json()
    assert report["checked"] == 72
    spikes = [f for f in report["flags"] if "spike" in f["kinds"]]
    assert spikes, "the injected spikes are found"

    admin.post("/corrections/propose/praha")
    queue = admin.get("/corrections/queue").json()
    worst = queue[0]
    assert "spike" in worst["kinds"]
    assert admin.post(f"/corrections/{worst['id']}/approve").json()["status"] == "approved"

    points = data.get("/stations/praha/series", params={"limit": 5000}).json()["points"]
    (fixed,) = [p for p in points if p["time"] == worst["time"]]
    assert fixed[worst["variable"]] == worst["proposed"]
    assert fixed["corrected"] == [worst["variable"]]
    assert data.get("/stations/praha/quality").json()["corrected"] == 1


def test_stuck_sensor_is_flagged_as_flatline(apps, post):
    _, admin, _ = apps
    send("http://ingest", STATIONS[:1], generate(T0, hours=48, seed=2, faults=Faults(flatlines=1)), post=post)
    flags = admin.post("/qc/praha").json()["flags"]
    assert sum("flatline" in f["kinds"] for f in flags) >= 20
