from datetime import timedelta
from pathlib import Path

from wxconfig import effective, load


def test_qc_defaults():
    qc = load(env={}).qc
    assert qc.max_step_per_hour == {"temp_c": 8.0, "humidity_pct": 40.0, "wind_ms": 20.0, "precip_mm": 60.0}
    assert qc.flatline_after == timedelta(hours=6)
    assert qc.spike_sigma == 4.0


def test_a_profile_overrides_one_variable_of_a_table(tmp_path: Path):
    (tmp_path / "mountain.conf").write_text("qc.max-step-per-hour.temp_c = 12\n")
    steps = load("mountain", tmp_path, env={}).qc.max_step_per_hour
    assert steps["temp_c"] == 12.0
    assert steps["wind_ms"] == 20.0


def test_effective_shows_the_merged_values(tmp_path: Path):
    (tmp_path / "prod.conf").write_text("http.port = 9443\n")
    text = effective("prod", tmp_path, env={"WX_DB_PATH": "/data/wx.db"})
    assert "9443" in text
    assert "/data/wx.db" in text
    assert "${" not in text


def test_ingest_batch_limit_default_and_override(tmp_path: Path):
    assert load(env={}).ingest.max_batch == 1000
    (tmp_path / "small.conf").write_text("ingest.max-batch = 10\n")
    assert load("small", tmp_path, env={}).ingest.max_batch == 10


def test_climatological_range():
    assert load(env={}).qc.range["temp_c"] == (-40.0, 42.0)
