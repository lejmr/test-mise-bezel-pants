from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    station: str
    temperature: float  # °C
    humidity: float  # %
