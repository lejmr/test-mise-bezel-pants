"""Observation series: resampling to fixed steps and daily statistics."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, tzinfo

from wxmodel import Observation, Variable

from . import _native

# Precipitation accumulates; every other variable is a state, so its readings are averaged.
_SUMMED = {Variable.PRECIPITATION}


def _bucket(time: datetime, step: timedelta) -> datetime:
    epoch = datetime(1970, 1, 1, tzinfo=UTC)
    return epoch + (time - epoch) // step * step


def resample(observations: Iterable[Observation], step: timedelta = timedelta(hours=1)) -> list[Observation]:
    """One observation per station and step, at the start of the step; missing values do not count."""
    if step <= timedelta(0):
        raise ValueError("resample: step must be positive")
    groups: dict[tuple[str, datetime], dict[Variable, list[float]]] = defaultdict(lambda: defaultdict(list))
    for obs in observations:
        values = groups[(obs.station_id, _bucket(obs.time, step))]
        for variable, value in obs.values.items():
            if value is not None:
                values[variable].append(value)
    out = []
    for (station, start), values in sorted(groups.items()):
        merged: dict[Variable, float | None] = {
            v: (sum(xs) if v in _SUMMED else sum(xs) / len(xs)) for v, xs in values.items()
        }
        out.append(Observation(station, start, merged))
    return out


@dataclass(frozen=True, slots=True)
class DailyStats:
    station_id: str
    day: date
    variable: Variable
    minimum: float
    maximum: float
    mean: float
    total: float | None  # precipitation only
    count: int


def daily(observations: Iterable[Observation], tz: tzinfo = UTC) -> list[DailyStats]:
    """Min, max and mean of every variable per station and local calendar day of `tz`."""
    groups: dict[tuple[str, date, Variable], list[float]] = defaultdict(list)
    for obs in observations:
        day = obs.time.astimezone(tz).date()
        for variable, value in obs.values.items():
            if value is not None:
                groups[(obs.station_id, day, variable)].append(value)
    out = []
    for (station, day, variable), values in sorted(groups.items()):
        low, high, mean = _native.summary(values)
        total = sum(values) if variable in _SUMMED else None
        out.append(DailyStats(station, day, variable, low, high, mean, total, len(values)))
    return out
