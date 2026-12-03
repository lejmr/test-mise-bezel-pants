import math

import pytest

from wxtransform.units import UnknownUnit, convert, units_of
from wxtransform.units.convert import QUANTITIES


@pytest.mark.parametrize(
    ("value", "src", "dst", "expected"),
    [
        (0, "°C", "°F", 32),
        (100, "°C", "K", 373.15),
        (-40, "°F", "°C", -40),
        (36, "km/h", "m/s", 10),
        (1, "kn", "km/h", 1.852),
        (1013.25, "hPa", "inHg", 29.9213),
        (760, "mmHg", "hPa", 1013.25),
        (1, "in", "mm", 25.4),
    ],
)
def test_known_conversions(value, src, dst, expected):
    assert convert(value, src, dst) == pytest.approx(expected, rel=1e-4)


@pytest.mark.parametrize("quantity", list(QUANTITIES))
def test_every_pair_round_trips(quantity):
    for a in units_of(quantity):
        for b in units_of(quantity):
            assert math.isclose(convert(convert(12.5, a, b), b, a), 12.5, rel_tol=1e-12)


def test_unknown_unit_is_rejected():
    with pytest.raises(UnknownUnit):
        convert(1, "furlong", "m/s")


def test_units_of_different_quantities_do_not_convert():
    with pytest.raises(UnknownUnit, match="cannot convert"):
        convert(1, "hPa", "mm")
