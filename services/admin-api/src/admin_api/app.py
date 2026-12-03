import hmac
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AwareDatetime, BaseModel

from wxconfig import Settings, load
from wxcorrect import Kind, propose, run_qc
from wxstore import Correction, Store, StoredFlag


class FlagOut(BaseModel):
    time: AwareDatetime
    variable: str
    value: float
    kinds: list[Kind]


class StationFlag(FlagOut):
    station_id: str


class CorrectionOut(BaseModel):
    id: int
    station_id: str
    time: AwareDatetime
    variable: str
    original: float
    proposed: float
    status: str


class QueueItem(CorrectionOut):
    kinds: list[str]
    severity: float


class AuditEntry(BaseModel):
    correction_id: int
    action: str
    at: AwareDatetime


class QcSummary(BaseModel):
    station_id: str
    checked: int
    flagged: int


class Decided(BaseModel):
    approved: int


class Proposed(BaseModel):
    station_id: str
    proposed: int


class QcReport(BaseModel):
    station_id: str
    checked: int
    flags: list[FlagOut]


def create_app(store: Store | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or load()
    app = FastAPI(title="wx admin", version="0.1.0")
    app.state.store = store or Store.open(settings.database)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.http.cors_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["authorization"],
    )
    bearer = HTTPBearer(auto_error=False)

    def operator(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> None:
        """Changes need the configured token; without one configured nothing may change."""
        token = settings.admin.token
        if not token:
            raise HTTPException(503, "no admin token configured")
        if credentials is None or not hmac.compare_digest(credentials.credentials, token):
            raise HTTPException(401, "operator token required", headers={"WWW-Authenticate": "Bearer"})

    @app.post("/qc/{station_id}", dependencies=[Depends(operator)])
    def qc(station_id: str, start: AwareDatetime | None = None, end: AwareDatetime | None = None) -> QcReport:
        """Runs every check over the station's observations in the range; its flags replace the stored ones there."""
        if station_id not in {s.id for s in app.state.store.stations()}:
            raise HTTPException(404, f"unknown station {station_id}")
        observations = app.state.store.observations(station_id, start, end)
        flags = run_qc(observations, settings.qc)
        stored = [StoredFlag(f.station_id, f.time, f.variable, f.value, tuple(f.kinds)) for f in flags]
        app.state.store.replace_flags(station_id, start, end, stored)
        return QcReport(
            station_id=station_id,
            checked=len(observations),
            flags=[FlagOut(time=f.time, variable=f.variable.value, value=f.value, kinds=list(f.kinds)) for f in flags],
        )

    @app.post("/qc", dependencies=[Depends(operator)])
    def qc_all() -> list[QcSummary]:
        """Runs QC over every station's whole series; what each run found replaces that station's flags."""
        out = []
        for station in app.state.store.stations():
            report = qc(station.id)
            out.append(QcSummary(station_id=station.id, checked=report.checked, flagged=len(report.flags)))
        return out

    @app.get("/flags")
    def flags(station_id: str | None = None) -> list[StationFlag]:
        """Flags of the last QC run of every station (or of one), oldest first."""
        return [
            StationFlag(
                station_id=f.station_id, time=f.time, variable=f.variable.value, value=f.value, kinds=list(f.kinds)
            )
            for f in app.state.store.flags(station_id)
        ]

    @app.post("/corrections/propose/{station_id}", dependencies=[Depends(operator)])
    def propose_corrections(station_id: str) -> Proposed:
        """A pending correction for every stored flag of the station that has none pending yet."""
        store = app.state.store
        flagged = {(f.time, f.variable) for f in store.flags(station_id)}
        if not flagged:
            return Proposed(station_id=station_id, proposed=0)
        observations = store.observations(station_id)
        created = sum(
            store.propose(station_id, p.time, p.variable, p.original, p.proposed)
            for p in propose(observations, flagged)
        )
        return Proposed(station_id=station_id, proposed=created)

    def out(c: Correction) -> CorrectionOut:
        return CorrectionOut(
            id=c.id,
            station_id=c.station_id,
            time=c.time,
            variable=c.variable.value,
            original=c.original,
            proposed=c.proposed,
            status=c.status,
        )

    @app.get("/corrections")
    def corrections(status: str | None = None, station_id: str | None = None) -> list[CorrectionOut]:
        return [out(c) for c in app.state.store.corrections(status, station_id)]

    @app.get("/corrections/queue")
    def queue(station_id: str | None = None) -> list[QueueItem]:
        """Pending corrections, most severe first: flagged by more checks, then the larger change."""
        store = app.state.store
        kinds = {(f.station_id, f.time, f.variable): f.kinds for f in store.flags(station_id)}
        items = []
        for c in store.corrections("pending", station_id):
            found = kinds.get((c.station_id, c.time, c.variable), ())
            severity = len(found) * 1000 + abs(c.original - c.proposed)
            items.append(QueueItem(**out(c).model_dump(), kinds=sorted(found), severity=round(severity, 3)))
        return sorted(items, key=lambda i: (-i.severity, i.id))

    def decide(correction_id: int, action: str) -> CorrectionOut:
        decided = app.state.store.decide(correction_id, action, datetime.now(UTC))
        if decided is None:
            raise HTTPException(409, f"correction {correction_id} is not pending")
        return out(decided)

    @app.get("/audit")
    def audit() -> list[AuditEntry]:
        """Every decision about a correction, newest first."""
        entries = [AuditEntry(correction_id=c, action=a, at=at) for c, a, at in app.state.store.audit()]
        return entries[::-1]

    @app.post("/corrections/approve-all", dependencies=[Depends(operator)])
    def approve_all(station_id: str, kind: Kind | None = None) -> Decided:
        """Approves every pending correction of a station, or only those a given check flagged."""
        items = queue(station_id)
        chosen = [i for i in items if kind is None or kind.value in i.kinds]
        for item in chosen:
            decide(item.id, "approved")
        return Decided(approved=len(chosen))

    @app.post("/corrections/{correction_id}/approve", dependencies=[Depends(operator)])
    def approve(correction_id: int) -> CorrectionOut:
        return decide(correction_id, "approved")

    @app.post("/corrections/{correction_id}/reject", dependencies=[Depends(operator)])
    def reject(correction_id: int) -> CorrectionOut:
        return decide(correction_id, "rejected")

    return app
