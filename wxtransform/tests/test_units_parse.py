import pytest

from wxtransform.units import UnknownUnit, parse, to_base


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12 km/h", (12.0, "km/h")),
        ("-3.5°C", (-3.5, "°C")),
        ("1013 hPa", (1013.0, "hPa")),
        ("2,4 mm", (2.4, "mm")),
        ("15 kt", (15.0, "kn")),
        ("998 mbar", (998.0, "hPa")),
        ("  7 C ", (7.0, "°C")),
    ],
)
def test_parse_reads_value_and_unit(text, expected):
    assert parse(text) == expected


@pytest.mark.parametrize("text", ["", "km/h", "12", "12 km / h", "twelve km/h"])
def test_parse_rejects_malformed_text(text):
    with pytest.raises(ValueError):
        parse(text)


def test_parse_rejects_unknown_unit():
    with pytest.raises(UnknownUnit):
        parse("3 furlongs")


@pytest.mark.parametrize(
    ("text", "value", "unit"),
    [("36 km/h", 10.0, "m/s"), ("32 F", 0.0, "°C"), ("1 in", 25.4, "mm"), ("101.325 kPa", 1013.25, "hPa")],
)
def test_to_base_converts_to_the_stored_unit(text, value, unit):
    got_value, got_unit = to_base(text)
    assert got_unit == unit
    assert got_value == pytest.approx(value)
