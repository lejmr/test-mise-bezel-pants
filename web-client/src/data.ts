import type { components } from "./generated/data.d.ts";
import { type Fetch, type Query, request, url } from "./http.ts";

export type Station = components["schemas"]["StationOut"];
export type StationSummary = components["schemas"]["StationSummary"];
export type Point = components["schemas"]["Point"];
export type Page = components["schemas"]["Page"];
export type Series = components["schemas"]["Series"];
export type Quality = components["schemas"]["Quality"];

export interface Range {
  start?: string;
  end?: string;
}

/** The data API of the user UI. */
export function dataClient(base: string, fetchImpl: Fetch = fetch) {
  const get = <T>(path: string, query?: Query) => request<T>(fetchImpl, url(base, path, query));
  const id = encodeURIComponent;
  return {
    stations: () => get<StationSummary[]>("/stations"),
    station: (stationId: string) => get<Station>(`/stations/${id(stationId)}`),
    series: (stationId: string, range: Range & { offset?: number; limit?: number } = {}) =>
      get<Page>(`/stations/${id(stationId)}/series`, { ...range }),
    resampled: (stationId: string, stepMinutes: number, range: Range = {}) =>
      get<Series>(`/stations/${id(stationId)}/resampled`, { ...range, step_minutes: stepMinutes }),
    latest: (stationId: string) => get<Point>(`/stations/${id(stationId)}/latest`),
    quality: (stationId: string) => get<Quality>(`/stations/${id(stationId)}/quality`),
    /** The address of the series as CSV, for a download link. */
    csvUrl: (stationId: string, range: Range = {}) =>
      url(base, `/stations/${id(stationId)}/series.csv`, { ...range }),
  };
}

export type DataClient = ReturnType<typeof dataClient>;
