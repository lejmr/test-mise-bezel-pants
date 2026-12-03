export type Route = { page: "stations" } | { page: "station"; id: string; step: number; days: number };

/** `#/station/<id>?step=60&days=7` or anything else for the list. */
export function parseRoute(hash: string): Route {
  const match = /^#\/station\/([^?]+)(?:\?(.*))?$/.exec(hash);
  if (!match) return { page: "stations" };
  const params = new URLSearchParams(match[2] ?? "");
  const number = (key: string) => {
    const n = Number(params.get(key) ?? "0");
    return Number.isFinite(n) && n > 0 ? n : 0;
  };
  return { page: "station", id: decodeURIComponent(match[1]!), step: number("step"), days: number("days") };
}

/** The start of the last `days` days before `now`, as ISO; undefined for the whole series. */
export function startOf(days: number, now: Date): string | undefined {
  return days ? new Date(now.getTime() - days * 86_400_000).toISOString() : undefined;
}
