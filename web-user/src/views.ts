import type { Point, Station } from "@wx/client";
import { escapeHtml, formatTime, formatValue, LABELS, lineChart, table } from "@wx/ui";

export function stationList(stations: Station[]): string {
  return `<h1>Stanice</h1>${table(stations, [
    { header: "Stanice", cell: (s) => s.name, href: (s) => `#/station/${encodeURIComponent(s.id)}` },
    { header: "Nadmořská výška", cell: (s) => `${s.elevation_m.toFixed(0)} m`, align: "right" },
  ])}`;
}

export function failure(message: string): string {
  return `<p role="alert">Data nejsou k dispozici: ${escapeHtml(message)}</p>`;
}

const SHOWN = ["temp_c", "humidity_pct", "dew_point_c", "heat_index_c", "wind_ms", "precip_mm"] as const;

export function latestPanel(point: Point): string {
  const rows = SHOWN.map((v) => `<dt>${LABELS[v]}</dt><dd>${formatValue(v, point[v])}</dd>`).join("");
  return `<section><h2>Poslední měření ${formatTime(point.time)}</h2><dl>${rows}</dl></section>`;
}

const STEPS: [number, string][] = [
  [0, "Měření"],
  [60, "Hodinové průměry"],
  [360, "Šestihodinové průměry"],
];

export function stepLinks(stationId: string, current: number): string {
  const links = STEPS.map(([step, label]) =>
    step === current
      ? `<strong>${label}</strong>`
      : `<a href="#/station/${encodeURIComponent(stationId)}${step ? `?step=${step}` : ""}">${label}</a>`,
  );
  return `<nav>${links.join(" · ")}</nav>`;
}

export function stationPage(station: Station, points: Point[], latest: Point | null, step = 0): string {
  const chart = lineChart(points.map((p) => ({ time: p.time, value: p.temp_c ?? null })));
  return [
    `<p><a href="#/">← Stanice</a></p>`,
    `<h1>${escapeHtml(station.name)}</h1>`,
    latest ? latestPanel(latest) : "<p>Zatím žádná měření.</p>",
    stepLinks(station.id, step),
    `<section><h2>${LABELS.temp_c}</h2>${chart}</section>`,
  ].join("");
}
