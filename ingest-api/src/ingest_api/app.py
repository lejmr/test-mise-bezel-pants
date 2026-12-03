from fastapi import FastAPI
from pydantic import BaseModel

from wxconfig import Settings, load
from wxdb import Store


class Health(BaseModel):
    status: str
    stations: int


def create_app(store: Store | None = None, settings: Settings | None = None) -> FastAPI:
    """The app over a store; without one it opens the database the settings name."""
    settings = settings or load()
    app = FastAPI(title="wx ingest", version="0.1.0")
    app.state.store = store or Store.open(settings.database)

    @app.get("/healthz")
    def healthz() -> Health:
        return Health(status="ok", stations=len(app.state.store.stations()))

    return app
