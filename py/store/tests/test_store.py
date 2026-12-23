from model import Reading
from store import Store


def test_dew_points():
    s = Store()
    s.add(Reading("Praha", 20.0, 50.0))
    assert s.stations() == ["Praha"]
    assert s.dew_points("Praha") == [10.0]


def test_no_readings():
    assert Store().stations() == []


def test_empty_store():
    assert Store().stations() == []
