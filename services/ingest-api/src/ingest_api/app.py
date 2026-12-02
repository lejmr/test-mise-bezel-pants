import csv
import io
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, Field, ValidationError

from wxconfig import Settings, load
from wxmodel import InvalidObservation, Observation, Station, Variable, check
from wxstore import Store

# a station's clock may run a little ahead; more than this is a wrong clock, not weather from the future
FUTURE_TOLERANCE = timedelta(minutes=5)


class Health(BaseModel):
    status: str
    stations: int


class StationIn(BaseModel):
    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    elevation_m: float


class Reading(BaseModel):
    time: AwareDatetime
    temp_c: float | None = None
    humidity_pct: float | None = None
    wind_ms: float | None = None
    precip_mm: float | None = None


class Batch(BaseModel):
    station_id: str
    readings: list[Reading] = Field(min_length=1)


class Problem(BaseModel):
    index: int
    variable: str
    value: float
    reason: str


class Rejected(BaseModel):
    detail: str
    problems: list[Problem]


class Stored(BaseModel):
    observations: int
    values: int


class Registered(BaseModel):
    stations: int


class StationStats(BaseModel):
    station_id: str
    values: int
    newest: datetime | None


def _observation(station_id: str, reading: Reading) -> Observation:
    fields = reading.model_dump(exclude={"time"}, exclude_unset=True)
    time: datetime = reading.time
    return Observation(station_id, time, {Variable(k): v for k, v in fields.items()})


def create_app(
    store: Store | None = None,
    settings: Settings | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> FastAPI:
    """The app over a store; without one it opens the database the settings name."""
    settings = settings or load()
    app = FastAPI(title="wx ingest", version="0.1.0")
    app.state.store = store or Store.open(settings.database)

    @app.get("/healthz")
    def healthz() -> Health:
        return Health(status="ok", stations=len(app.state.store.stations()))

    @app.post(
        "/stations/{station_id}/observations.csv",
        status_code=201,
        response_model=Stored,
        responses={422: {"model": Rejected}},
        openapi_extra={"requestBody": {"content": {"text/csv": {"schema": {"type": "string"}}}, "required": True}},
    )
    def post_csv(station_id: str, body: bytes = Body(media_type="text/csv")) -> Stored | JSONResponse:
        """The same batch as CSV with a header row: `time` and any of the variable columns; an empty cell is null."""
        try:
            rows = list(csv.DictReader(io.StringIO(body.decode("utf-8"))))
        except UnicodeDecodeError as err:
            raise HTTPException(400, "CSV must be UTF-8") from err
        readings = [{k: (v if v != "" else None) for k, v in row.items()} for row in rows]
        try:
            batch = Batch.model_validate({"station_id": station_id, "readings": readings})
        except ValidationError as err:
            raise HTTPException(422, err.errors(include_url=False, include_context=False)) from err
        return post_observations(batch)

    @app.post(
        "/stations.csv",
        response_model=Registered,
        openapi_extra={"requestBody": {"content": {"text/csv": {"schema": {"type": "string"}}}, "required": True}},
    )
    def post_stations_csv(body: bytes = Body(media_type="text/csv")) -> Registered:
        """Registers or updates every station of a CSV with the header id,name,latitude,longitude,elevation_m."""
        try:
            rows = list(csv.DictReader(io.StringIO(body.decode("utf-8"))))
            stations = [(r["id"], StationIn.model_validate(r)) for r in rows]
        except (UnicodeDecodeError, KeyError) as err:
            raise HTTPException(400, f"not a station CSV: {err}") from err
        except ValidationError as err:
            raise HTTPException(422, err.errors(include_url=False, include_context=False)) from err
        for station_id, station in stations:
            put_station(station_id, station)
        return Registered(stations=len(stations))

    @app.get("/ingest/stats")
    def ingest_stats() -> list[StationStats]:
        """What every registered station has delivered so far."""
        return [
            StationStats(station_id=sid, values=n, newest=newest)
            for sid, (n, newest) in app.state.store.counts().items()
        ]

    @app.put("/stations/{station_id}", status_code=204)
    def put_station(station_id: str, body: StationIn) -> None:
        app.state.store.put_station(Station(station_id, **body.model_dump()))

    @app.post("/observations", status_code=201, response_model=Stored, responses={422: {"model": Rejected}})
    def post_observations(batch: Batch) -> Stored | JSONResponse:
        """A batch of one station's readings. A variable left out was not measured, null means the reading failed.

        A physically impossible value rejects the whole batch: the station is broken, not the weather.
        """
        if len(batch.readings) > settings.ingest.max_batch:
            raise HTTPException(413, f"at most {settings.ingest.max_batch} readings in one batch")
        if batch.station_id not in {s.id for s in app.state.store.stations()}:
            raise HTTPException(404, f"unknown station {batch.station_id}")
        observations = [_observation(batch.station_id, r) for r in batch.readings]
        problems = []
        horizon = clock() + FUTURE_TOLERANCE
        for index, obs in enumerate(observations):
            if obs.time > horizon:
                problems.append(
                    Problem(index=index, variable="time", value=obs.time.timestamp(), reason="in the future")
                )
        for index, obs in enumerate(observations):
            try:
                check(obs)
            except InvalidObservation as err:
                problems += [
                    Problem(index=index, variable=p.variable.value, value=p.value, reason=p.reason)
                    for p in err.problems
                ]
        if problems:
            rejected = Rejected(detail="implausible values", problems=problems)
            return JSONResponse(rejected.model_dump(), status_code=422)
        return Stored(observations=len(observations), values=app.state.store.put_observations(observations))

    return app
