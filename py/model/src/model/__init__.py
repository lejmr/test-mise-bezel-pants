from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    station: str
    temperature: float  # °C
    humidity: float  # %


def label1(r: Reading) -> str:
    return f"{r.station}: {r.temperature + 1} °C"


def label2(r: Reading) -> str:
    return f"{r.station}: {r.temperature + 2} °C"


def label3(r: Reading) -> str:
    return f"{r.station}: {r.temperature + 3} °C"
