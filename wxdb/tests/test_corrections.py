from datetime import UTC, datetime

from wxdb import Store
from wxmodel import Station, Variable

T0 = datetime(2026, 11, 1, 6, tzinfo=UTC)


def store() -> Store:
    s = Store.memory()
    s.put_station(Station("praha", "Praha", 50.0, 14.4, 300))
    return s


def test_a_proposal_is_pending_once():
    s = store()
    assert s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.1)
    assert not s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.2)
    (c,) = s.corrections("pending")
    assert (c.station_id, c.time, c.variable, c.original, c.proposed) == ("praha", T0, Variable.TEMPERATURE, 25.0, 5.1)
    assert s.corrections("approved") == []
    assert s.corrections(station_id="brno") == []


def test_decision_is_final_and_audited():
    s = store()
    s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.1)
    (c,) = s.corrections()
    later = T0.replace(hour=9)
    decided = s.decide(c.id, "approved", later)
    assert decided is not None
    assert decided.status == "approved"
    assert s.decide(c.id, "rejected", later) is None
    assert s.audit() == [(c.id, "approved", later)]
    assert s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.0)  # a new proposal for the same value is allowed
