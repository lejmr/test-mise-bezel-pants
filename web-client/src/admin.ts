import type { components } from "./generated/admin.d.ts";
import { type Fetch, type Query, request, url } from "./http.ts";

export type QcReport = components["schemas"]["QcReport"];
export type StationFlag = components["schemas"]["StationFlag"];
export type Correction = components["schemas"]["CorrectionOut"];
export type QueueItem = components["schemas"]["QueueItem"];
export type Proposed = components["schemas"]["Proposed"];
export type AuditEntry = components["schemas"]["AuditEntry"];
export type Decided = components["schemas"]["Decided"];

/** The admin API; every change carries the operator's token. */
export function adminClient(base: string, token: string, fetchImpl: Fetch = fetch) {
  const headers = { authorization: `Bearer ${token}` };
  const get = <T>(path: string, query?: Query) => request<T>(fetchImpl, url(base, path, query), { headers });
  const post = <T>(path: string, query?: Query) =>
    request<T>(fetchImpl, url(base, path, query), { method: "POST", headers });
  const id = encodeURIComponent;
  return {
    runQc: (stationId: string) => post<QcReport>(`/qc/${id(stationId)}`),
    flags: (stationId?: string) => get<StationFlag[]>("/flags", { station_id: stationId }),
    propose: (stationId: string) => post<Proposed>(`/corrections/propose/${id(stationId)}`),
    queue: (stationId?: string) => get<QueueItem[]>("/corrections/queue", { station_id: stationId }),
    corrections: (status?: string) => get<Correction[]>("/corrections", { status }),
    approve: (correctionId: number) => post<Correction>(`/corrections/${correctionId}/approve`),
    reject: (correctionId: number) => post<Correction>(`/corrections/${correctionId}/reject`),
    audit: () => get<AuditEntry[]>("/audit"),
    approveAll: (stationId: string, kind?: "step" | "spike" | "flatline") =>
      post<Decided>("/corrections/approve-all", { station_id: stationId, kind }),
  };
}

export type AdminClient = ReturnType<typeof adminClient>;
