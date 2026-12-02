from datetime import UTC, datetime, timedelta

from wxmodel import Station, Variable
from wxstore import Store, StoredFlag

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def flag(hour, station="praha", kinds=("step",)):
    return StoredFlag(station, T0 + timedelta(hours=hour), Variable.TEMPERATURE, 20.0, kinds)


def test_flags_replace_the_checked_range_only():
    s = Store.memory()
    s.put_station(Station("praha", "Praha", 50.0, 14.4, 300))
    s.replace_flags("praha", None, None, [flag(1), flag(5), flag(9)])
    s.replace_flags("praha", T0 + timedelta(hours=4), T0 + timedelta(hours=8), [flag(6, kinds=("spike", "step"))])
    assert [(f.time.hour, f.kinds) for f in s.flags("praha")] == [
        (1, ("step",)),
        (6, ("spike", "step")),
        (9, ("step",)),
    ]


def test_flags_of_all_stations():
    s = Store.memory()
    for sid in ("praha", "brno"):
        s.put_station(Station(sid, sid, 50.0, 14.4, 300))
    s.replace_flags("praha", None, None, [flag(2)])
    s.replace_flags("brno", None, None, [flag(1, "brno")])
    assert [f.station_id for f in s.flags()] == ["brno", "praha"]
    assert s.flags("praha") == [flag(2)]
