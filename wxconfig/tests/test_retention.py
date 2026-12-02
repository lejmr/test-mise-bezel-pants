from datetime import UTC, datetime
from pathlib import Path

from wxconfig import Period, load


def test_retention_default_is_two_years():
    assert load(env={}).database.retention == Period(years=2)


def test_retention_from_a_profile(tmp_path: Path):
    (tmp_path / "short.conf").write_text("database.retention = 30d\n")
    assert load("short", tmp_path, env={}).database.retention == Period(days=30)


def test_period_before_a_moment():
    now = datetime(2026, 3, 31, 12, tzinfo=UTC)
    assert Period(months=1).before(now) == datetime(2026, 2, 28, 12, tzinfo=UTC)
    assert Period(years=2).before(now) == datetime(2024, 3, 31, 12, tzinfo=UTC)
    assert Period(days=31).before(now) == datetime(2026, 2, 28, 12, tzinfo=UTC)
