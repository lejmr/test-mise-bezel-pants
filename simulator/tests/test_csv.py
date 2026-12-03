import csv
import io
from datetime import UTC, datetime

from simulator import STATIONS, generate, observations_csv, stations_csv
from wxmodel import Observation, Variable


def test_stations_csv_has_a_row_per_station():
    rows = list(csv.DictReader(io.StringIO(stations_csv(STATIONS))))
    assert [r["id"] for r in rows] == ["praha", "brno", "snezka"]
    assert rows[2]["elevation_m"] == "1603"


def test_observations_round_trip_through_csv():
    obs = generate(datetime(2026, 11, 1, tzinfo=UTC), hours=2)["brno"]
    rows = list(csv.DictReader(io.StringIO(observations_csv(obs))))
    assert len(rows) == 6
    assert float(rows[0]["temp_c"]) == obs[0].get(Variable.TEMPERATURE)


def test_missing_value_is_an_empty_cell():
    obs = Observation("praha", datetime(2026, 11, 1, tzinfo=UTC), {Variable.TEMPERATURE: None})
    assert observations_csv([obs]).splitlines()[1] == "2026-11-01T00:00:00+00:00,,,,"
