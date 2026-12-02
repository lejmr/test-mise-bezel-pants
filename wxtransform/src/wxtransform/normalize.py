"""Readings as stations send them, with units, into observations in the stored units."""

from collections.abc import Mapping
from datetime import datetime

from wxmodel import Observation, Variable
from wxunits import to_base

_FIELDS = {
    "temperature": Variable.TEMPERATURE,
    "humidity": Variable.HUMIDITY,
    "wind": Variable.WIND_SPEED,
    "precipitation": Variable.PRECIPITATION,
}
_STORED_UNIT = {
    Variable.TEMPERATURE: "°C",
    Variable.WIND_SPEED: "m/s",
    Variable.PRECIPITATION: "mm",
}


class UnknownField(ValueError):
    pass


def _value(variable: Variable, raw: str | float | None) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, int | float):
        return float(raw)  # a bare number is already in the stored unit
    text = raw.strip()
    if variable is Variable.HUMIDITY:
        return float(text.removesuffix("%").strip().replace(",", "."))
    value, unit = to_base(text)
    if unit != _STORED_UNIT[variable]:
        raise ValueError(f"{variable.value}: {raw!r} is not a {_STORED_UNIT[variable]} quantity")
    return value


def normalize(station_id: str, time: datetime, readings: Mapping[str, str | float | None]) -> Observation:
    """An observation from named readings ("temperature": "41 F", "wind": "12 km/h", "humidity": "81 %")."""
    values: dict[Variable, float | None] = {}
    for name, raw in readings.items():
        if name not in _FIELDS:
            raise UnknownField(name)
        values[_FIELDS[name]] = _value(_FIELDS[name], raw)
    return Observation(station_id, time, values)
