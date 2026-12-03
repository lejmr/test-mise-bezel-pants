import io
from datetime import UTC, datetime, timedelta

import pytest

from wxcli.main import main
from wxconfig import load
from wxmodel import Observation, Station, Variable
from wxstore import Store

NOW = datetime(2026, 11, 3, 12, tzinfo=UTC)


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "wx.db"
    monkeypatch.setenv("WX_DB_PATH", str(path))
    store = Store.open(load(env={"WX_DB_PATH": str(path)}).database)
    store.put_station(Station("praha", "Praha-Libuš", 50.0, 14.4, 302))
    store.put_station(Station("brno", "Brno", 49.2, 16.6, 241))
    start = datetime(2026, 11, 2, tzinfo=UTC)
    store.put_observations(
        Observation("praha", start + timedelta(hours=h), {Variable.TEMPERATURE: float(h), Variable.PRECIPITATION: 0.5})
        for h in range(24)
    )
    store.close()


def run(*argv):
    out = io.StringIO()
    code = main(list(argv), out, NOW)
    return code, out.getvalue().splitlines()


def test_stations(db):
    code, lines = run("stations")
    assert code == 0
    assert lines == ["brno\tBrno\t0\t-", "praha\tPraha-Libuš\t48\t2026-11-02 23:00"]


def test_summary_per_day_and_variable(db):
    code, lines = run("summary", "praha", "--days", "2")
    assert code == 0
    assert lines == [
        "2026-11-02\tprecip_mm\t0.5\t0.5\t0.5 mm\ttotal 12.0 mm",
        "2026-11-02\ttemp_c\t0.0\t23.0\t11.5 °C",
    ]


def test_summary_of_an_unknown_station(db):
    assert run("summary", "nowhere")[0] == 2


def test_prune_keeps_the_retention_period(db, monkeypatch):
    monkeypatch.setenv("WX_PROFILE", "")
    code, lines = run("prune")
    assert (code, lines) == (0, ["deleted 0 readings older than 2024-11-03"])


def test_qc_prints_what_it_flags(tmp_path, monkeypatch):
    path = tmp_path / "qc.db"
    monkeypatch.setenv("WX_DB_PATH", str(path))
    store = Store.open(load(env={"WX_DB_PATH": str(path)}).database)
    store.put_station(Station("praha", "Praha", 50.0, 14.4, 302))
    temps = [5.0, 5.2, 5.1, 5.3, 5.2, 5.1, 25.0, 5.2, 5.1, 5.3, 5.2, 5.1, 5.2]
    start = datetime(2026, 11, 2, tzinfo=UTC)
    store.put_observations(
        Observation("praha", start + timedelta(hours=i), {Variable.TEMPERATURE: t}) for i, t in enumerate(temps)
    )
    store.close()
    code, lines = run("qc", "praha")
    assert code == 0
    assert lines[0].startswith("2026-11-02 06:00\ttemp_c\t25.0\t")
    assert "spike" in lines[0]
