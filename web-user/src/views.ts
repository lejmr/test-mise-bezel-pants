import type { Station } from "@wx/client";
import { escapeHtml, table } from "@wx/ui";

export function stationList(stations: Station[]): string {
  return `<h1>Stanice</h1>${table(stations, [
    { header: "Stanice", cell: (s) => s.name, href: (s) => `#/station/${encodeURIComponent(s.id)}` },
    { header: "Nadmořská výška", cell: (s) => `${s.elevation_m.toFixed(0)} m`, align: "right" },
  ])}`;
}

export function failure(message: string): string {
  return `<p role="alert">Data nejsou k dispozici: ${escapeHtml(message)}</p>`;
}
