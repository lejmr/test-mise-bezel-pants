from calc import dew_point
from model import Reading


class Store:
    def __init__(self) -> None:
        self._readings: list[Reading] = []

    def add(self, reading: Reading) -> None:
        self._readings.append(reading)

    def stations(self) -> list[str]:
        return sorted({r.station for r in self._readings})

    def dew_points(self, station: str) -> list[float]:
        return [dew_point(r.temperature, r.humidity) for r in self._readings if r.station == station]
