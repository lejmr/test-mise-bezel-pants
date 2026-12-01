from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class Variable(StrEnum):
    """A measured quantity and the unit it is stored in."""

    TEMPERATURE = "temp_c"
    HUMIDITY = "humidity_pct"
    WIND_SPEED = "wind_ms"
    PRECIPITATION = "precip_mm"

    @property
    def unit(self) -> str:
        return {"temp_c": "°C", "humidity_pct": "%", "wind_ms": "m/s", "precip_mm": "mm"}[self.value]


@dataclass(frozen=True, slots=True)
class Station:
    id: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Station":
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            latitude=float(data["latitude"]),
            longitude=float(data["longitude"]),
            elevation_m=float(data["elevation_m"]),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Observation:
    """One reading of one station. A variable the station does not measure is None."""

    station_id: str
    time: datetime
    values: dict[Variable, float | None] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.time.tzinfo is None:
            raise ValueError("observation time must be timezone-aware")

    def get(self, variable: Variable) -> float | None:
        return self.values.get(variable)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Observation":
        time = datetime.fromisoformat(str(data["time"]).replace("Z", "+00:00"))
        values = {v: (None if data.get(v.value) is None else float(data[v.value])) for v in Variable if v.value in data}
        return cls(station_id=str(data["station_id"]), time=time.astimezone(UTC), values=values)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"station_id": self.station_id, "time": self.time.astimezone(UTC).isoformat()}
        out.update({v.value: value for v, value in self.values.items()})
        return out
