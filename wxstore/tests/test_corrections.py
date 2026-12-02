from datetime import UTC, datetime

from wxmodel import Station, Variable
from wxstore import Store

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


def test_approved_corrections_replace_values_when_asked():
    from wxmodel import Observation

    s = store()
    s.put_observations([Observation("praha", T0, {Variable.TEMPERATURE: 25.0, Variable.HUMIDITY: 80.0})])
    s.propose("praha", T0, Variable.TEMPERATURE, 25.0, 5.1)
    (c,) = s.corrections()
    assert s.observations("praha", corrected=True)[0].get(Variable.TEMPERATURE) == 25.0  # pending, not applied
    s.decide(c.id, "approved", T0)
    (raw,) = s.observations("praha")
    (fixed,) = s.observations("praha", corrected=True)
    assert raw.get(Variable.TEMPERATURE) == 25.0
    assert fixed.get(Variable.TEMPERATURE) == 5.1
    assert fixed.get(Variable.HUMIDITY) == 80.0
    assert s.corrected_values("praha") == {(T0, Variable.TEMPERATURE)}
