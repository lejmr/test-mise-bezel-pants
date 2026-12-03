export type Route = { page: "stations" } | { page: "station"; id: string };

export function parseRoute(hash: string): Route {
  const match = /^#\/station\/([^?]+)$/.exec(hash);
  return match ? { page: "station", id: decodeURIComponent(match[1]!) } : { page: "stations" };
}
