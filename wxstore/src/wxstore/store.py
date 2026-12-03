import sqlite3
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from wxconfig import DatabaseSettings
from wxmodel import Observation, Station, Variable

# Migrations in order; PRAGMA user_version counts the applied ones, so an old file is brought up to date on open.
MIGRATIONS = [
    """
CREATE TABLE station (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    elevation_m REAL NOT NULL
);
CREATE TABLE reading (
    station_id TEXT NOT NULL REFERENCES station(id),
    time INTEGER NOT NULL,  -- seconds since the epoch, UTC
    variable TEXT NOT NULL,
    value REAL,
    PRIMARY KEY (station_id, time, variable)
);
""",
    "CREATE INDEX reading_time ON reading(time);",
    """
CREATE TABLE flag (
    station_id TEXT NOT NULL REFERENCES station(id),
    time INTEGER NOT NULL,
    variable TEXT NOT NULL,
    value REAL NOT NULL,
    kinds TEXT NOT NULL,  -- comma separated check names
    PRIMARY KEY (station_id, time, variable)
);
""",
    """
CREATE TABLE correction (
    id INTEGER PRIMARY KEY,
    station_id TEXT NOT NULL REFERENCES station(id),
    time INTEGER NOT NULL,
    variable TEXT NOT NULL,
    original REAL NOT NULL,
    proposed REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'  -- pending, approved, rejected
);
CREATE UNIQUE INDEX correction_pending ON correction(station_id, time, variable) WHERE status = 'pending';
""",
    """
CREATE TABLE audit (
    id INTEGER PRIMARY KEY,
    correction_id INTEGER NOT NULL REFERENCES correction(id),
    action TEXT NOT NULL,  -- approved, rejected
    at INTEGER NOT NULL
);
""",
]


@dataclass(frozen=True, slots=True)
class StoredFlag:
    station_id: str
    time: datetime
    variable: Variable
    value: float
    kinds: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Correction:
    id: int
    station_id: str
    time: datetime
    variable: Variable
    original: float
    proposed: float
    status: str


def _epoch(time: datetime) -> int:
    return int(time.timestamp())


class Store:
    def __init__(self, conn: sqlite3.Connection):
        # A web server calls from several threads; one connection, one at a time.
        self._lock = threading.RLock()
        self._conn = conn
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def _migrate(self) -> None:
        (version,) = self._conn.execute("PRAGMA user_version").fetchone()
        if version > len(MIGRATIONS):
            raise RuntimeError(f"database schema {version} is newer than this wxstore ({len(MIGRATIONS)})")
        for number, script in enumerate(MIGRATIONS[version:], start=version + 1):
            with self._conn:
                self._conn.executescript(f"BEGIN; {script} PRAGMA user_version = {number}; COMMIT;")

    @property
    def schema_version(self) -> int:
        return self._conn.execute("PRAGMA user_version").fetchone()[0]

    @classmethod
    def open(cls, settings: DatabaseSettings) -> Store:
        timeout = settings.busy_timeout.total_seconds()
        return cls(sqlite3.connect(Path(settings.path), timeout=timeout, check_same_thread=False))

    @classmethod
    def memory(cls) -> Store:
        return cls(sqlite3.connect(":memory:", check_same_thread=False))

    def close(self) -> None:
        self._conn.close()

    def put_station(self, station: Station) -> None:
        with self._lock, self._conn as c:  # one transaction, committed on success
            c.execute(
                "INSERT INTO station VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET name = excluded.name, "
                "latitude = excluded.latitude, longitude = excluded.longitude, elevation_m = excluded.elevation_m",
                (station.id, station.name, station.latitude, station.longitude, station.elevation_m),
            )

    def stations(self) -> list[Station]:
        with self._lock:
            rows = self._conn.execute("SELECT id, name, latitude, longitude, elevation_m FROM station ORDER BY id")
            return [Station(*row) for row in rows]

    def put_observations(self, observations: Iterable[Observation]) -> int:
        """Stores every value; a value already stored for the same station, time and variable is replaced."""
        with self._lock:
            rows = [
                (o.station_id, _epoch(o.time), variable.value, value)
                for o in observations
                for variable, value in o.values.items()
            ]
            with self._conn as c:  # one transaction, committed on success
                c.executemany("INSERT OR REPLACE INTO reading VALUES (?, ?, ?, ?)", rows)
            return len(rows)

    def observations(
        self, station_id: str, start: datetime | None = None, end: datetime | None = None, corrected: bool = False
    ) -> list[Observation]:
        """Observations of a station from `start` (inclusive) to `end` (exclusive), oldest first; with `corrected`,
        every approved correction replaces the value it corrects."""
        lo = _epoch(start) if start else -(2**62)
        hi = _epoch(end) if end else 2**62
        with self._lock:
            rows = self._conn.execute(
                "SELECT time, variable, value FROM reading WHERE station_id = ? AND time >= ? AND time < ? "
                "ORDER BY time, variable",
                (station_id, lo, hi),
            ).fetchall()
            fixes = {}
            if corrected:
                fixes = {
                    (t, v): p
                    for t, v, p in self._conn.execute(
                        "SELECT time, variable, proposed FROM correction WHERE station_id = ? AND status = 'approved' "
                        "AND time >= ? AND time < ? ORDER BY id",
                        (station_id, lo, hi),
                    )
                }
        by_time: dict[int, dict[Variable, float | None]] = {}
        for time, variable, value in rows:
            by_time.setdefault(time, {})[Variable(variable)] = fixes.get((time, variable), value)
        return [Observation(station_id, datetime.fromtimestamp(t, UTC), values) for t, values in by_time.items()]

    def corrected_values(self, station_id: str) -> set[tuple[datetime, Variable]]:
        """(time, variable) of every value an approved correction replaces."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT time, variable FROM correction WHERE station_id = ? AND status = 'approved'", (station_id,)
            ).fetchall()
        return {(datetime.fromtimestamp(t, UTC), Variable(v)) for t, v in rows}

    def replace_flags(
        self, station_id: str, start: datetime | None, end: datetime | None, flags: Iterable[StoredFlag]
    ) -> int:
        """The flags of a QC run replace the station's flags in the range it checked."""
        lo = _epoch(start) if start else -(2**62)
        hi = _epoch(end) if end else 2**62
        rows = [(f.station_id, _epoch(f.time), f.variable.value, f.value, ",".join(f.kinds)) for f in flags]
        with self._lock, self._conn as c:
            c.execute("DELETE FROM flag WHERE station_id = ? AND time >= ? AND time < ?", (station_id, lo, hi))
            c.executemany("INSERT INTO flag VALUES (?, ?, ?, ?, ?)", rows)
        return len(rows)

    def flags(self, station_id: str | None = None) -> list[StoredFlag]:
        """Stored flags, oldest first; of one station or of all."""
        query = "SELECT station_id, time, variable, value, kinds FROM flag"
        args: tuple = ()
        if station_id:
            query += " WHERE station_id = ?"
            args = (station_id,)
        with self._lock:
            rows = self._conn.execute(query + " ORDER BY time, station_id, variable", args).fetchall()
        return [
            StoredFlag(sid, datetime.fromtimestamp(t, UTC), Variable(var), value, tuple(kinds.split(",")))
            for sid, t, var, value, kinds in rows
        ]

    def propose(self, station_id: str, time: datetime, variable: Variable, original: float, proposed: float) -> bool:
        """A pending correction; False when one is already pending for the same value."""
        with self._lock, self._conn as c:
            cursor = c.execute(
                "INSERT OR IGNORE INTO correction (station_id, time, variable, original, proposed) "
                "VALUES (?, ?, ?, ?, ?)",
                (station_id, _epoch(time), variable.value, original, proposed),
            )
            return cursor.rowcount == 1

    def corrections(self, status: str | None = None, station_id: str | None = None) -> list[Correction]:
        clauses, args = [], []
        if status:
            clauses.append("status = ?")
            args.append(status)
        if station_id:
            clauses.append("station_id = ?")
            args.append(station_id)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        query = "SELECT id, station_id, time, variable, original, proposed, status FROM correction"
        with self._lock:
            rows = self._conn.execute(query + where + " ORDER BY id", args).fetchall()
        return [
            Correction(i, s, datetime.fromtimestamp(t, UTC), Variable(v), o, p, st) for i, s, t, v, o, p, st in rows
        ]

    def decide(self, correction_id: int, action: str, at: datetime) -> Correction | None:
        """Approves or rejects a pending correction and records it in the audit log; None when none is pending."""
        if action not in ("approved", "rejected"):
            raise ValueError(f"unknown action {action}")
        with self._lock, self._conn as c:
            cursor = c.execute(
                "UPDATE correction SET status = ? WHERE id = ? AND status = 'pending'", (action, correction_id)
            )
            if cursor.rowcount != 1:
                return None
            c.execute(
                "INSERT INTO audit (correction_id, action, at) VALUES (?, ?, ?)", (correction_id, action, _epoch(at))
            )
        (decided,) = [x for x in self.corrections() if x.id == correction_id]
        return decided

    def audit(self) -> list[tuple[int, str, datetime]]:
        """(correction id, action, time) of every decision, oldest first."""
        with self._lock:
            rows = self._conn.execute("SELECT correction_id, action, at FROM audit ORDER BY id").fetchall()
        return [(cid, action, datetime.fromtimestamp(at, UTC)) for cid, action, at in rows]

    def prune(self, before: datetime) -> int:
        """Deletes readings and flags older than `before`, keeps corrections and their audit; returns how many
        readings it deleted."""
        with self._lock, self._conn as c:
            deleted = c.execute("DELETE FROM reading WHERE time < ?", (_epoch(before),)).rowcount
            c.execute("DELETE FROM flag WHERE time < ?", (_epoch(before),))
        return deleted

    def counts(self) -> dict[str, tuple[int, datetime | None]]:
        """Per station: how many values are stored and the time of the newest one."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT s.id, count(r.value), max(r.time) FROM station s LEFT JOIN reading r ON r.station_id = s.id "
                "GROUP BY s.id ORDER BY s.id"
            )
            return {sid: (n, datetime.fromtimestamp(t, UTC) if t is not None else None) for sid, n, t in rows}

    def latest(self, station_id: str) -> Observation | None:
        """The most recent observation of a station."""
        with self._lock:
            row = self._conn.execute("SELECT max(time) FROM reading WHERE station_id = ?", (station_id,)).fetchone()
            if row[0] is None:
                return None
            return self.observations(station_id, datetime.fromtimestamp(row[0], UTC))[0]
