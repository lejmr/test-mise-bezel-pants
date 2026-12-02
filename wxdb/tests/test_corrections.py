from datetime import UTC, datetime

from wxdb import Store
from wxmodel import Station, Variable

T0 = datetime(2026, 11, 1, 6, tzinfo=UTC)


def test_a_proposal_is_pending_once():
    s = Store.memory()
    s.put_station(Station("praha", "Praha", 50.0, 14.4, 300))
    assert s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.1)
    assert not s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.2)
    (c,) = s.corrections("pending")
    assert (c.station_id, c.time, c.variable, c.original, c.proposed) == ("praha", T0, Variable.TEMPERATURE, 25.0, 5.1)
    assert s.corrections("approved") == []
    assert s.corrections(station_id="brno") == []
