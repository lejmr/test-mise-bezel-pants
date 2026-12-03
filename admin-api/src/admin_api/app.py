from fastapi import FastAPI, HTTPException
from pydantic import AwareDatetime, BaseModel

from wxconfig import Settings, load
from wxdb import Store

from .corrections import Kind, run_qc


class FlagOut(BaseModel):
    time: AwareDatetime
    variable: str
    value: float
    kinds: list[Kind]


class QcReport(BaseModel):
    station_id: str
    checked: int
    flags: list[FlagOut]


def create_app(store: Store | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or load()
    app = FastAPI(title="wx admin", version="0.1.0")
    app.state.store = store or Store.open(settings.database)

    @app.post("/qc/{station_id}")
    def qc(station_id: str, start: AwareDatetime | None = None, end: AwareDatetime | None = None) -> QcReport:
        """Runs every check over the station's observations in the range and reports what they flag."""
        if station_id not in {s.id for s in app.state.store.stations()}:
            raise HTTPException(404, f"unknown station {station_id}")
        observations = app.state.store.observations(station_id, start, end)
        flags = run_qc(observations, settings.qc)
        return QcReport(
            station_id=station_id,
            checked=len(observations),
            flags=[FlagOut(time=f.time, variable=f.variable.value, value=f.value, kinds=list(f.kinds)) for f in flags],
        )

    return app
