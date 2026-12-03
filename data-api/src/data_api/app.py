from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from wxconfig import Settings, load
from wxdb import Store


class StationOut(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float


def create_app(store: Store | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or load()
    app = FastAPI(title="wx data", version="0.1.0")
    app.state.store = store or Store.open(settings.database)

    def station_or_404(station_id: str) -> StationOut:
        for s in app.state.store.stations():
            if s.id == station_id:
                return StationOut(**s.to_dict())
        raise HTTPException(404, f"unknown station {station_id}")

    @app.get("/stations")
    def stations() -> list[StationOut]:
        return [StationOut(**s.to_dict()) for s in app.state.store.stations()]

    @app.get("/stations/{station_id}")
    def station(station_id: str) -> StationOut:
        return station_or_404(station_id)

    return app
