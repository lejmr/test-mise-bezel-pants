import sqlite3
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from wxconfig import DatabaseSettings
from wxmodel import Observation, Station, Variable

SCHEMA = """
CREATE TABLE IF NOT EXISTS station (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    elevation_m REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reading (
    station_id TEXT NOT NULL REFERENCES station(id),
    time INTEGER NOT NULL,  -- seconds since the epoch, UTC
    variable TEXT NOT NULL,
    value REAL,
    PRIMARY KEY (station_id, time, variable)
);
"""


def _epoch(time: datetime) -> int:
    return int(time.timestamp())


class Store:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    @classmethod
    def open(cls, settings: DatabaseSettings) -> "Store":
        timeout = settings.busy_timeout.total_seconds()
        return cls(sqlite3.connect(Path(settings.path), timeout=timeout))

    @classmethod
    def memory(cls) -> "Store":
        return cls(sqlite3.connect(":memory:"))

    def close(self) -> None:
        self._conn.close()

    def put_station(self, station: Station) -> None:
        with self._conn as c:  # one transaction, committed on success
            c.execute(
                "INSERT INTO station VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET name = excluded.name, "
                "latitude = excluded.latitude, longitude = excluded.longitude, elevation_m = excluded.elevation_m",
                (station.id, station.name, station.latitude, station.longitude, station.elevation_m),
            )

    def stations(self) -> list[Station]:
        rows = self._conn.execute("SELECT id, name, latitude, longitude, elevation_m FROM station ORDER BY id")
        return [Station(*row) for row in rows]

    def put_observations(self, observations: Iterable[Observation]) -> int:
        """Stores every value; a value already stored for the same station, time and variable is replaced."""
        rows = [
            (o.station_id, _epoch(o.time), variable.value, value)
            for o in observations
            for variable, value in o.values.items()
        ]
        with self._conn as c:  # one transaction, committed on success
            c.executemany("INSERT OR REPLACE INTO reading VALUES (?, ?, ?, ?)", rows)
        return len(rows)

    def observations(self, station_id: str) -> list[Observation]:
        """Every observation of a station, oldest first."""
        rows = self._conn.execute(
            "SELECT time, variable, value FROM reading WHERE station_id = ? ORDER BY time, variable", (station_id,)
        )
        by_time: dict[int, dict[Variable, float | None]] = {}
        for time, variable, value in rows:
            by_time.setdefault(time, {})[Variable(variable)] = value
        return [Observation(station_id, datetime.fromtimestamp(t, UTC), values) for t, values in by_time.items()]
