"""The same data as CSV, the format of stations that upload files instead of calling the API."""

import csv
import io

from wxmodel import Observation, Station, Variable

COLUMNS = ["time", *(v.value for v in Variable)]


def stations_csv(stations: list[Station]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["id", "name", "latitude", "longitude", "elevation_m"])
    for s in stations:
        writer.writerow([s.id, s.name, s.latitude, s.longitude, s.elevation_m])
    return out.getvalue()


def observations_csv(observations: list[Observation]) -> str:
    """One row per observation; a missing value is an empty cell."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for o in observations:
        writer.writerow([o.time.isoformat(), *("" if o.get(v) is None else o.get(v) for v in Variable)])
    return out.getvalue()
