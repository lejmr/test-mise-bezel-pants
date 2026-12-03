export type Route = { page: "stations" } | { page: "station"; id: string } | { page: "audit" };

export function parseRoute(hash: string): Route {
  if (hash === "#/audit") return { page: "audit" };
  const match = /^#\/station\/([^?]+)$/.exec(hash);
  return match ? { page: "station", id: decodeURIComponent(match[1]!) } : { page: "stations" };
}
