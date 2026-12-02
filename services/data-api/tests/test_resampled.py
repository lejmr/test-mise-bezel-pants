def test_hourly_means(client):
    points = client.get("/stations/praha/resampled").json()["points"]
    assert len(points) == 24
    assert points[0]["time"] == "2026-11-01T00:00:00Z"
    assert points[0]["temp_c"] == 1.0  # mean of 0, 1, 2


def test_six_hour_steps_in_a_range(client):
    params = {"step_minutes": 360, "start": "2026-11-01T06:00:00Z"}
    points = client.get("/stations/praha/resampled", params=params).json()["points"]
    assert [p["time"][11:16] for p in points] == ["06:00", "12:00", "18:00"]


def test_step_bounds(client):
    assert client.get("/stations/praha/resampled", params={"step_minutes": 5}).status_code == 422


def test_latest(client):
    assert client.get("/stations/praha/latest").json()["time"] == "2026-11-01T23:40:00Z"


def test_latest_without_data_is_404(client):
    assert client.get("/stations/brno/latest").status_code == 404
