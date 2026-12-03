import csv
import io
from collections.abc import Set as AbstractSet
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import AwareDatetime, BaseModel

from wxconfig import Settings, load
from wxmodel import Observation, Variable
from wxstore import Store
from wxtransform import derive, precip_intensity, resample


class StationOut(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float


class StationSummary(StationOut):
    values: int
    newest: AwareDatetime | None


class Point(BaseModel):
    time: AwareDatetime
    temp_c: float | None = None
    humidity_pct: float | None = None
    wind_ms: float | None = None
    precip_mm: float | None = None
    dew_point_c: float | None = None
    heat_index_c: float | None = None
    apparent_c: float | None = None
    precip_intensity: str | None = None
    corrected: list[str] = []


class Series(BaseModel):
    station_id: str
    points: list[Point]


class Quality(BaseModel):
    station_id: str
    values: int
    flagged: int
    corrected: int


class Page(Series):
    total: int
    offset: int
    limit: int


def _point(
    obs: Observation, corrected: AbstractSet[tuple[datetime, Variable]] = frozenset(), per_hour: float = 3.0
) -> Point:
    """The values (corrected where an operator approved it) and what follows from them: dew point, heat index and
    the rain intensity, with `per_hour` readings of this kind in an hour (3 for the stations' 20 minute steps)."""
    derived = derive(obs)
    precip = obs.get(Variable.PRECIPITATION)
    return Point(
        time=obs.time,
        dew_point_c=derived.dew_point_c,
        heat_index_c=derived.heat_index_c,
        apparent_c=derived.apparent_c,
        precip_intensity=None if precip is None else precip_intensity(precip * per_hour),
        corrected=sorted(v.value for t, v in corrected if t == obs.time),
        **{v.value: value for v, value in obs.values.items()},
    )


def create_app(store: Store | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or load()
    app = FastAPI(title="wx data", version="0.1.0")
    app.state.store = store or Store.open(settings.database)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.http.cors_origins), allow_methods=["GET"])

    def station_or_404(station_id: str) -> StationOut:
        for s in app.state.store.stations():
            if s.id == station_id:
                return StationOut(**s.to_dict())
        raise HTTPException(404, f"unknown station {station_id}")

    @app.get("/stations")
    def stations() -> list[StationSummary]:
        """Every station with how many values it has delivered and when the newest is from."""
        counts = app.state.store.counts()
        out = []
        for s in app.state.store.stations():
            values, newest = counts.get(s.id, (0, None))
            out.append(StationSummary(**s.to_dict(), values=values, newest=newest))
        return out

    @app.get("/stations/{station_id}")
    def station(station_id: str) -> StationOut:
        return station_or_404(station_id)

    @app.get("/stations/{station_id}/series")
    def series(
        station_id: str,
        start: AwareDatetime | None = None,
        end: AwareDatetime | None = None,
        offset: int = Query(0, ge=0),
        limit: int = Query(500, ge=1, le=5000),
    ) -> Page:
        """Observations from `start` (inclusive) to `end` (exclusive), oldest first, a page at a time."""
        station_or_404(station_id)
        if start and end and end <= start:
            raise HTTPException(422, "end must be after start")
        observations = app.state.store.observations(station_id, start, end, corrected=True)
        page = observations[offset : offset + limit]
        fixed = app.state.store.corrected_values(station_id)
        return Page(
            station_id=station_id,
            points=[_point(o, fixed) for o in page],
            total=len(observations),
            offset=offset,
            limit=limit,
        )

    @app.get("/stations/{station_id}/resampled")
    def resampled(
        station_id: str,
        start: AwareDatetime | None = None,
        end: AwareDatetime | None = None,
        step_minutes: int = Query(60, ge=10, le=1440),
    ) -> Series:
        """The series averaged to fixed steps (precipitation summed), each point at the start of its step."""
        station_or_404(station_id)
        observations = resample(
            app.state.store.observations(station_id, start, end, corrected=True), timedelta(minutes=step_minutes)
        )
        return Series(station_id=station_id, points=[_point(o, per_hour=60 / step_minutes) for o in observations])

    @app.get("/stations/{station_id}/series.csv", response_class=PlainTextResponse)
    def series_csv(station_id: str, start: AwareDatetime | None = None, end: AwareDatetime | None = None) -> str:
        """The corrected series as CSV, one row per observation, for spreadsheets."""
        station_or_404(station_id)
        columns = ["time", *(v.value for v in Variable), "corrected"]
        fixed = app.state.store.corrected_values(station_id)
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(columns)
        for obs in app.state.store.observations(station_id, start, end, corrected=True):
            values = ["" if obs.get(v) is None else obs.get(v) for v in Variable]
            marked = " ".join(sorted(v.value for t, v in fixed if t == obs.time))
            writer.writerow([obs.time.isoformat(), *values, marked])
        return out.getvalue()

    @app.get("/stations/{station_id}/quality")
    def quality(station_id: str) -> Quality:
        """How many of the station's values quality control flagged and how many an operator corrected."""
        station_or_404(station_id)
        store = app.state.store
        values, _ = store.counts().get(station_id, (0, None))
        return Quality(
            station_id=station_id,
            values=values,
            flagged=len(store.flags(station_id)),
            corrected=len(store.corrected_values(station_id)),
        )

    @app.get("/stations/{station_id}/latest")
    def latest(station_id: str) -> Point:
        station_or_404(station_id)
        obs = app.state.store.latest(station_id)
        if obs is None:
            raise HTTPException(404, f"no observations of {station_id}")
        (fixed,) = app.state.store.observations(station_id, obs.time, obs.time + timedelta(seconds=1), corrected=True)
        return _point(fixed, app.state.store.corrected_values(station_id))

    return app
