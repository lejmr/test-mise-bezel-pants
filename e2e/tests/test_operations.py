import csv
import io
from datetime import UTC, datetime, timedelta

from simulator import STATIONS, Faults, generate, send
from wxconfig import Period

from .conftest import T0


def test_corrected_series_exports_to_csv_with_the_marks(apps, post):
    _, admin, data = apps
    send(
        "http://ingest",
        STATIONS[:1],
        generate(T0, hours=24, seed=11, faults=Faults(spike_rate=0.03)),
        post=post,
    )
    admin.post("/qc/praha")
    admin.post("/corrections/propose/praha")
    approved = admin.post("/corrections/approve-all", params={"station_id": "praha", "kind": "spike"}).json()[
        "approved"
    ]
    assert approved > 0
    rows = list(csv.DictReader(io.StringIO(data.get("/stations/praha/series.csv").text)))
    assert len(rows) == 72
    assert sum(bool(r["corrected"]) for r in rows) == approved


def test_retention_drops_old_observations_and_keeps_new(apps, post):
    ingest, _, data = apps
    send("http://ingest", STATIONS[:1], generate(T0, hours=48), post=post)
    store = ingest.app.state.store
    now = T0 + timedelta(days=2)
    assert store.prune(Period(days=1).before(now)) == 4 * 72
    assert data.get("/stations").json()[0]["values"] == 4 * 72
    assert store.observations("praha")[0].time == datetime(2026, 11, 2, tzinfo=UTC)
