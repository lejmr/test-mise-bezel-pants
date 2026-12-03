"""Sends generated data to the ingest API the way a station would: register, then batches of readings."""

import json
import urllib.request
from collections.abc import Callable, Iterable
from typing import Any

from wxmodel import Observation, Station

Post = Callable[[str, str, Any], int]  # (method, url, json body) -> status


def http(method: str, url: str, body: Any) -> int:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), method=method, headers={"content-type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.status


def batches(observations: list[Observation], size: int) -> Iterable[list[Observation]]:
    for i in range(0, len(observations), size):
        yield observations[i : i + size]


def send(
    base_url: str, stations: list[Station], data: dict[str, list[Observation]], batch: int = 100, post: Post = http
) -> int:
    """Registers every station and posts its observations; returns how many readings were sent."""
    base = base_url.rstrip("/")
    sent = 0
    for station in stations:
        body = {k: v for k, v in station.to_dict().items() if k != "id"}
        post("PUT", f"{base}/stations/{station.id}", body)
        for chunk in batches(data.get(station.id, []), batch):
            readings = [{k: v for k, v in o.to_dict().items() if k != "station_id"} for o in chunk]
            post("POST", f"{base}/observations", {"station_id": station.id, "readings": readings})
            sent += len(chunk)
    return sent
