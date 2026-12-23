from model import Reading


def test_reading():
    assert Reading("Praha", 20.0, 50.0).station == "Praha"
