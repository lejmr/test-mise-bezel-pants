CSV = "id,name,latitude,longitude,elevation_m\npraha,Praha,50.0,14.4,302\nbrno,Brno,49.2,16.6,241\n"


def post(client, text):
    return client.post("/stations.csv", content=text, headers={"content-type": "text/csv"})


def test_every_station_of_the_csv_is_registered(client, store):
    assert post(client, CSV).json() == {"stations": 2}
    assert [s.id for s in store.stations()] == ["brno", "praha"]


def test_a_bad_row_registers_nothing(client, store):
    assert post(client, CSV + "x,X,95,0,0\n").status_code == 422
    assert store.stations() == []


def test_a_csv_without_an_id_column_is_400(client):
    assert post(client, "name\nPraha\n").status_code == 400
