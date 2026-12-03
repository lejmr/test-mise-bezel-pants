"""Every quantity has a base unit; a conversion goes through it, so n units need 2n functions, not n squared."""

from collections.abc import Callable


class UnknownUnit(ValueError):
    pass


Pair = tuple[Callable[[float], float], Callable[[float], float]]  # (to base, from base)


def _scale(factor: float) -> Pair:
    return (lambda v: v * factor, lambda v: v / factor)


QUANTITIES: dict[str, dict[str, Pair]] = {
    "temperature": {  # base °C
        "°C": _scale(1.0),
        "°F": (lambda v: (v - 32.0) * 5.0 / 9.0, lambda v: v * 9.0 / 5.0 + 32.0),
        "K": (lambda v: v - 273.15, lambda v: v + 273.15),
    },
    "speed": {  # base m/s
        "m/s": _scale(1.0),
        "km/h": _scale(1 / 3.6),
        "kn": _scale(1852 / 3600),
        "mph": _scale(0.44704),
    },
    "pressure": {  # base hPa
        "hPa": _scale(1.0),
        "Pa": _scale(0.01),
        "kPa": _scale(10.0),
        "inHg": _scale(33.8638866667),
        "mmHg": _scale(1.33322387415),
    },
    "precipitation": {  # base mm
        "mm": _scale(1.0),
        "cm": _scale(10.0),
        "in": _scale(25.4),
    },
}

_QUANTITY_OF = {unit: q for q, units in QUANTITIES.items() for unit in units}


def units_of(quantity: str) -> list[str]:
    return list(QUANTITIES[quantity])


def convert(value: float, from_unit: str, to_unit: str) -> float:
    for unit in (from_unit, to_unit):
        if unit not in _QUANTITY_OF:
            raise UnknownUnit(unit)
    if _QUANTITY_OF[from_unit] != _QUANTITY_OF[to_unit]:
        raise UnknownUnit(f"cannot convert {from_unit} to {to_unit}")
    units = QUANTITIES[_QUANTITY_OF[from_unit]]
    return units[to_unit][1](units[from_unit][0](value))
