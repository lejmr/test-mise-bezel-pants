def test_series_in_a_range(client):
    body = client.get("/stations/praha/series", params={"start": "2026-11-01T01:00:00Z", "end": "2026-11-01T02:00:00Z"})
    points = body.json()["points"]
    assert [p["time"] for p in points] == ["2026-11-01T01:00:00Z", "2026-11-01T01:20:00Z", "2026-11-01T01:40:00Z"]
    assert points[0]["temp_c"] == 3.0
    assert points[0]["wind_ms"] is None


def test_whole_series_without_a_range(client):
    assert len(client.get("/stations/praha/series").json()["points"]) == 72


def test_station_without_data_has_an_empty_series(client):
    body = client.get("/stations/brno/series").json()
    assert (body["points"], body["total"]) == ([], 0)


def test_end_before_start_is_422(client):
    params = {"start": "2026-11-02T00:00:00Z", "end": "2026-11-01T00:00:00Z"}
    assert client.get("/stations/praha/series", params=params).status_code == 422


def test_series_of_an_unknown_station_is_404(client):
    assert client.get("/stations/nowhere/series").status_code == 404


def test_points_carry_dew_point_and_heat_index(client):
    (point,) = client.get(
        "/stations/praha/series", params={"start": "2026-11-01T00:00:00Z", "end": "2026-11-01T00:01:00Z"}
    ).json()["points"]
    assert point["temp_c"] == 0.0
    assert abs(point["dew_point_c"] - (-3.0)) < 0.2
    assert point["heat_index_c"] == 0.0


def test_pages_cover_the_series_once(client):
    seen = []
    for offset in range(0, 72, 30):
        page = client.get("/stations/praha/series", params={"offset": offset, "limit": 30}).json()
        assert page["total"] == 72
        seen += [p["time"] for p in page["points"]]
    assert len(seen) == len(set(seen)) == 72


def test_points_carry_the_rain_intensity(client, store):
    from datetime import timedelta

    from wxmodel import Observation, Variable

    from .conftest import T0

    store.put_observations([Observation("praha", T0 + timedelta(days=1), {Variable.PRECIPITATION: 1.5})])
    point = client.get("/stations/praha/latest").json()
    assert point["precip_intensity"] == "moderate"  # 1.5 mm in 20 minutes is 4.5 mm/h
    assert client.get("/stations/praha/series", params={"limit": 1}).json()["points"][0]["precip_intensity"] is None


def test_series_as_csv(client):
    response = client.get("/stations/praha/series.csv", params={"end": "2026-11-01T00:40:00Z"})
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text.splitlines() == [
        "time,temp_c,humidity_pct,wind_ms,precip_mm,corrected",
        "2026-11-01T00:00:00+00:00,0.0,80.0,,,",
        "2026-11-01T00:20:00+00:00,1.0,80.0,,,",
    ]


def test_points_carry_the_apparent_temperature_when_the_wind_is_known(client, store):
    from datetime import timedelta

    from wxmodel import Observation, Variable

    from .conftest import T0

    values: dict[Variable, float | None] = {
        Variable.TEMPERATURE: 10.0,
        Variable.HUMIDITY: 40.0,
        Variable.WIND_SPEED: 10.0,
    }
    store.put_observations([Observation("praha", T0 + timedelta(days=2), values)])
    assert abs(client.get("/stations/praha/latest").json()["apparent_c"] - 0.6) < 0.1
