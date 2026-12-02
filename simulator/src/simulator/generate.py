import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from wxmodel import Observation, Station, Variable

STATIONS = [
    Station("praha", "Praha-Libuš", 50.008, 14.447, 302),
    Station("brno", "Brno-Tuřany", 49.153, 16.689, 241),
    Station("snezka", "Sněžka", 50.736, 15.740, 1603),
]


@dataclass(frozen=True, slots=True)
class Faults:
    """Share of readings turned into spikes, and how many stuck-sensor episodes of how many hours per station."""

    spike_rate: float = 0.0
    flatlines: int = 0
    flatline_hours: int = 8


def _clean(station: Station, start: datetime, hours: int, step: timedelta, rng: random.Random) -> list[Observation]:
    base = 10.0 - station.elevation_m * 0.0065  # standard lapse rate
    out = []
    steps = int(timedelta(hours=hours) / step)
    for i in range(steps):
        time = start + i * step
        hour = time.hour + time.minute / 60
        temp = base + 5 * math.sin((hour - 9) / 24 * 2 * math.pi) + rng.gauss(0, 0.3)
        humidity = min(100.0, max(20.0, 75 - 3 * (temp - base) + rng.gauss(0, 2)))
        wind = max(0.0, rng.gammavariate(2.0, 1.5 + station.elevation_m / 800))
        precip = round(rng.expovariate(2.0), 1) if rng.random() < 0.05 else 0.0
        values: dict[Variable, float | None] = {
            Variable.TEMPERATURE: round(temp, 1),
            Variable.HUMIDITY: round(humidity, 0),
            Variable.WIND_SPEED: round(wind, 1),
            Variable.PRECIPITATION: precip,
        }
        out.append(Observation(station.id, time, values))
    return out


def _inject(observations: list[Observation], faults: Faults, step: timedelta, rng: random.Random) -> list[Observation]:
    out = list(observations)
    temp = Variable.TEMPERATURE
    for i, obs in enumerate(out):
        value = obs.get(temp)
        if value is not None and rng.random() < faults.spike_rate:
            out[i] = Observation(
                obs.station_id, obs.time, obs.values | {temp: round(value + rng.choice([-1, 1]) * 15, 1)}
            )
    length = int(timedelta(hours=faults.flatline_hours) / step)
    for _ in range(faults.flatlines):
        if len(out) <= length:
            break
        first = rng.randrange(0, len(out) - length)
        stuck = out[first].get(temp)
        for j in range(first, first + length):
            out[j] = Observation(out[j].station_id, out[j].time, out[j].values | {temp: stuck})
    return out


def generate(
    start: datetime,
    hours: int,
    step: timedelta = timedelta(minutes=20),
    seed: int = 1,
    faults: Faults = Faults(),
    stations: list[Station] = STATIONS,
) -> dict[str, list[Observation]]:
    """Observations of every station from `start`, one per `step`, the same for the same seed."""
    if start.tzinfo is None:
        raise ValueError("start must be timezone-aware")
    rng = random.Random(seed)
    return {s.id: _inject(_clean(s, start, hours, step, rng), faults, step, rng) for s in stations}
