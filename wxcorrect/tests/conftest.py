from datetime import UTC, datetime, timedelta

from wxmodel import Observation, Variable

T0 = datetime(2026, 11, 1, tzinfo=UTC)


def hourly(temps, station="praha"):
    return [Observation(station, T0 + timedelta(hours=i), {Variable.TEMPERATURE: t}) for i, t in enumerate(temps)]
