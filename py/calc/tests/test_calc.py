from calc import dew_point


def test_dew_point():
    assert dew_point(20.0, 50.0) == 10.0
