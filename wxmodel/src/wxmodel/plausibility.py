"""Physical limits of each variable. A value outside them is an error of the station, not weather."""

from dataclasses import dataclass

from .model import Observation, Variable

LIMITS: dict[Variable, tuple[float, float]] = {
    Variable.TEMPERATURE: (-90.0, 60.0),
    Variable.HUMIDITY: (0.0, 100.0),
    Variable.WIND_SPEED: (0.0, 115.0),
    Variable.PRECIPITATION: (0.0, 500.0),
}


@dataclass(frozen=True, slots=True)
class Problem:
    variable: Variable
    value: float
    reason: str


class InvalidObservation(ValueError):
    def __init__(self, problems: list[Problem]):
        self.problems = problems
        super().__init__("; ".join(f"{p.variable.value}={p.value}: {p.reason}" for p in problems))


def problems(obs: Observation) -> list[Problem]:
    found = []
    for variable, value in obs.values.items():
        if value is None:
            continue
        if value != value:  # NaN compares unequal to itself
            found.append(Problem(variable, value, "not a number"))
            continue
        low, high = LIMITS[variable]
        if not low <= value <= high:
            found.append(Problem(variable, value, f"outside [{low:g}, {high:g}] {variable.unit}"))
    return found


def check(obs: Observation) -> Observation:
    """The observation itself, or InvalidObservation listing every implausible value."""
    found = problems(obs)
    if found:
        raise InvalidObservation(found)
    return obs
