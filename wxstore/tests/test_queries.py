import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from wxmodel import Observation, Station, Variable
from wxstore import Store
from wxstore.store import MIGRATIONS

T0 = datetime(2026, 11, 1, tzinfo=UTC)


@pytest.fixture
def store():
    s = Store.memory()
    s.put_station(Station("praha", "Praha", 50.0, 14.4, 300))
    s.put_observations(
        [Observation("praha", T0 + timedelta(hours=h), {Variable.TEMPERATURE: float(h)}) for h in range(24)]
    )
    return s


def test_range_includes_start_and_excludes_end(store):
    got = store.observations("praha", T0 + timedelta(hours=5), T0 + timedelta(hours=8))
    assert [o.get(Variable.TEMPERATURE) for o in got] == [5.0, 6.0, 7.0]


def test_open_ended_ranges(store):
    assert len(store.observations("praha", start=T0 + timedelta(hours=20))) == 4
    assert len(store.observations("praha", end=T0 + timedelta(hours=2))) == 2


def test_latest(store):
    assert store.latest("praha").get(Variable.TEMPERATURE) == 23.0
    assert store.latest("brno") is None


def test_a_new_database_has_every_migration(store):
    assert store.schema_version == len(MIGRATIONS)


def test_an_older_file_is_migrated_on_open(tmp_path):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(f"BEGIN; {MIGRATIONS[0]} PRAGMA user_version = 1; COMMIT;")
    conn.close()
    store = Store(sqlite3.connect(path))
    assert store.schema_version == len(MIGRATIONS)
    names = {r[0] for r in store._conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert "reading_time" in names


def test_a_newer_file_is_refused(tmp_path):
    path = tmp_path / "new.db"
    conn = sqlite3.connect(path)
    conn.execute(f"PRAGMA user_version = {len(MIGRATIONS) + 1}")
    conn.close()
    with pytest.raises(RuntimeError, match="newer"):
        Store(sqlite3.connect(path))


def test_counts_per_station(store):
    store.put_station(Station("brno", "Brno", 49.2, 16.6, 240))
    counts = store.counts()
    assert counts["praha"] == (24, T0 + timedelta(hours=23))
    assert counts["brno"] == (0, None)


def test_prune_deletes_older_readings_only(store):
    assert store.prune(T0 + timedelta(hours=20)) == 20
    assert len(store.observations("praha")) == 4
