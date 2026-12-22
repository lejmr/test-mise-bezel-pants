from fastapi import FastAPI

from model import Reading
from store import Store

app = FastAPI(title="data-api", version="0.1.0")
store = Store()
store.add(Reading("Praha", 20.0, 50.0))


@app.get("/stations")
def stations() -> list[str]:
    return store.stations()


@app.get("/stations/{station}/dew-points")
def dew_points(station: str) -> list[float]:
    return store.dew_points(station)
