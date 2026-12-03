export type Route = { page: "stations" } | { page: "station"; id: string; step: number };

/** `#/station/<id>?step=60` or anything else for the list. */
export function parseRoute(hash: string): Route {
  const match = /^#\/station\/([^?]+)(?:\?(.*))?$/.exec(hash);
  if (!match) return { page: "stations" };
  const step = Number(new URLSearchParams(match[2] ?? "").get("step") ?? "0");
  return { page: "station", id: decodeURIComponent(match[1]!), step: Number.isFinite(step) ? step : 0 };
}
