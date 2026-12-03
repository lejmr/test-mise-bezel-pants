"""Values as stations write them: a number, a space or none, and a unit ("12 km/h", "-3.5°C", "1013 hPa")."""

import re

from .convert import _QUANTITY_OF, UnknownUnit, convert

_VALUE = re.compile(r"^\s*([-+]?\d+(?:[.,]\d+)?)\s*(\S+)\s*$")
_BASE = {"temperature": "°C", "speed": "m/s", "pressure": "hPa", "precipitation": "mm"}
_ALIASES = {"C": "°C", "F": "°F", "degC": "°C", "kt": "kn", "kph": "km/h", "ms": "m/s", "mbar": "hPa", "mb": "hPa"}


def parse(text: str) -> tuple[float, str]:
    """(value, unit) from a reading; a decimal comma is accepted and unit aliases are normalised."""
    found = _VALUE.match(text)
    if not found:
        raise ValueError(f"not a value with a unit: {text!r}")
    number, unit = found.groups()
    unit = _ALIASES.get(unit, unit)
    if unit not in _QUANTITY_OF:
        raise UnknownUnit(unit)
    return float(number.replace(",", ".")), unit


def to_base(text: str) -> tuple[float, str]:
    """A reading converted to the base unit of its quantity: °C, m/s, hPa or mm."""
    value, unit = parse(text)
    base = _BASE[_QUANTITY_OF[unit]]
    return convert(value, unit, base), base
