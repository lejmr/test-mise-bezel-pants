from .conftest import T0


def test_series_shows_approved_corrections_and_marks_them(client, store):
    from wxmodel import Variable

    store.propose("praha", T0, Variable.TEMPERATURE, 0.0, 0.5)
    (c,) = store.corrections()
    store.decide(c.id, "approved", T0)
    first = client.get("/stations/praha/series", params={"limit": 2}).json()["points"]
    assert (first[0]["temp_c"], first[0]["corrected"]) == (0.5, ["temp_c"])
    assert (first[1]["temp_c"], first[1]["corrected"]) == (1.0, [])


def test_quality_counts_flags_and_corrections(client, store):
    from wxmodel import Variable
    from wxstore import StoredFlag

    store.replace_flags("praha", None, None, [StoredFlag("praha", T0, Variable.TEMPERATURE, 0.0, ("step",))])
    store.propose("praha", T0, Variable.TEMPERATURE, 0.0, 0.5)
    (c,) = store.corrections()
    store.decide(c.id, "approved", T0)
    assert client.get("/stations/praha/quality").json() == {
        "station_id": "praha",
        "values": 144,
        "flagged": 1,
        "corrected": 1,
    }
