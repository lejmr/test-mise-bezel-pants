"""Quality control of a station's observations with the wxqc checks and the thresholds of wxconfig."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from wxconfig import QcSettings
from wxmodel import Observation, Variable

from . import _wxqc


class Kind(StrEnum):
    STEP = "step"
    FLATLINE = "flatline"
    SPIKE = "spike"
    RANGE = "range"


_BITS = {Kind.STEP: _wxqc.STEP, Kind.FLATLINE: _wxqc.FLATLINE, Kind.SPIKE: _wxqc.SPIKE, Kind.RANGE: _wxqc.RANGE}
SPIKE_HALF_WINDOW = 6


@dataclass(frozen=True, slots=True)
class Flag:
    station_id: str
    time: datetime
    variable: Variable
    value: float
    kinds: tuple[Kind, ...]


def run_qc(observations: Sequence[Observation], settings: QcSettings) -> list[Flag]:
    """Every suspicious value of one station's observations (oldest first), with the checks that found it.

    Precipitation is not checked for a flatline: it is zero for days on end.
    """
    if not observations:
        return []
    station = observations[0].station_id
    times = [int(o.time.timestamp()) for o in observations]
    flags = []
    for variable in Variable:
        values = [o.get(variable) for o in observations]
        if all(v is None for v in values):
            continue
        series = _wxqc.Series(values, times)
        series.step(settings.max_step_per_hour[variable.value])
        series.spike(SPIKE_HALF_WINDOW, settings.spike_sigma)
        series.range(*settings.range[variable.value])
        if variable is not Variable.PRECIPITATION:
            series.flatline(int(settings.flatline_after.total_seconds()))
        for i, bits in enumerate(series.flags):
            if bits:
                kinds = tuple(k for k, bit in _BITS.items() if bits & bit)
                flags.append(Flag(station, observations[i].time, variable, values[i] or 0.0, kinds))
    return sorted(flags, key=lambda f: (f.time, f.variable.value))
