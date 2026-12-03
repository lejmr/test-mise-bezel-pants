from .conftest import T0


def test_series_shows_approved_corrections_and_marks_them(client, store):
    from wxmodel import Variable

    store.propose("praha", T0, Variable.TEMPERATURE, 0.0, 0.5)
    (c,) = store.corrections()
    store.decide(c.id, "approved", T0)
    first = client.get("/stations/praha/series", params={"limit": 2}).json()["points"]
    assert (first[0]["temp_c"], first[0]["corrected"]) == (0.5, ["temp_c"])
    assert (first[1]["temp_c"], first[1]["corrected"]) == (1.0, [])
