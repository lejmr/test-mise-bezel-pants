"""Values computed from what a station measured."""

from dataclasses import dataclass

from wxmodel import Observation, Variable

from . import _native


@dataclass(frozen=True, slots=True)
class Derived:
    dew_point_c: float | None
    heat_index_c: float | None


def derive(obs: Observation) -> Derived:
    """Dew point and heat index where temperature and humidity are both known (and humidity above zero)."""
    temp, humidity = obs.get(Variable.TEMPERATURE), obs.get(Variable.HUMIDITY)
    if temp is None or humidity is None or humidity <= 0:
        return Derived(None, None)
    return Derived(_native.dew_point(temp, humidity), _native.heat_index(temp, humidity))
