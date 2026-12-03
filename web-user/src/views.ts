import type { Point, Quality, Station, StationSummary } from "@wx/client";
import { escapeHtml, formatTime, formatValue, LABELS, lineChart, table } from "@wx/ui";

export function stationList(stations: StationSummary[]): string {
  return `<h1>Stanice</h1>${table(stations, [
    { header: "Stanice", cell: (s) => s.name, href: (s) => `#/station/${encodeURIComponent(s.id)}` },
    { header: "Nadmořská výška", cell: (s) => `${s.elevation_m.toFixed(0)} m`, align: "right" },
    { header: "Poslední měření", cell: (s) => (s.newest ? formatTime(s.newest) : "–") },
  ])}`;
}

export function failure(message: string): string {
  return `<p role="alert">Data nejsou k dispozici: ${escapeHtml(message)}</p>`;
}

const SHOWN = [
  "temp_c",
  "humidity_pct",
  "dew_point_c",
  "heat_index_c",
  "apparent_c",
  "wind_ms",
  "precip_mm",
] as const;

const INTENSITY: Record<string, string> = {
  none: "bez srážek",
  light: "slabé",
  moderate: "mírné",
  heavy: "silné",
  violent: "přívalové",
};

export function latestPanel(point: Point): string {
  const intensity = point.precip_intensity
    ? ` (${INTENSITY[point.precip_intensity] ?? point.precip_intensity})`
    : "";
  const rows = SHOWN.map(
    (v) => `<dt>${LABELS[v]}</dt><dd>${formatValue(v, point[v])}${v === "precip_mm" ? intensity : ""}</dd>`,
  ).join("");
  return `<section><h2>Poslední měření ${formatTime(point.time)}</h2><dl>${rows}</dl></section>`;
}

const STEPS: [number, string][] = [
  [0, "Měření"],
  [60, "Hodinové průměry"],
  [360, "Šestihodinové průměry"],
];

const PERIODS: [number, string][] = [
  [1, "Den"],
  [7, "Týden"],
  [0, "Vše"],
];

function href(stationId: string, step: number, days: number): string {
  const query = new URLSearchParams();
  if (step) query.set("step", String(step));
  if (days) query.set("days", String(days));
  const qs = query.toString();
  return `#/station/${encodeURIComponent(stationId)}${qs ? `?${qs}` : ""}`;
}

function choices(options: [number, string][], current: number, link: (value: number) => string): string {
  return options
    .map(([value, label]) =>
      value === current ? `<strong>${label}</strong>` : `<a href="${link(value)}">${label}</a>`,
    )
    .join(" · ");
}

export function stepLinks(stationId: string, current: number, days = 0): string {
  return `<nav>${choices(STEPS, current, (step) => href(stationId, step, days))}</nav>`;
}

export function periodLinks(stationId: string, step: number, current: number): string {
  return `<nav>${choices(PERIODS, current, (days) => href(stationId, step, days))}</nav>`;
}

export function qualityBadge(quality: Quality): string {
  if (quality.values === 0) return "";
  const share = (quality.corrected / quality.values) * 100;
  const text = quality.corrected
    ? `${quality.corrected} hodnot opraveno operátorem (${share.toFixed(1)} %)`
    : "Bez oprav";
  return `<p class="quality">${text}</p>`;
}

const CHARTED = ["temp_c", "humidity_pct", "wind_ms"] as const;

export function stationPage(
  station: Station,
  points: Point[],
  latest: Point | null,
  step = 0,
  quality: Quality | null = null,
  days = 0,
  csvUrl = "",
): string {
  const charts = CHARTED.filter((v) => points.some((p) => p[v] !== null && p[v] !== undefined)).map((v) => {
    const chart = lineChart(
      points.map((p) => ({ time: p.time, value: p[v] ?? null, marked: (p.corrected ?? []).includes(v) })),
    );
    return `<section><h2>${LABELS[v]}</h2>${chart}</section>`;
  });
  return [
    `<p><a href="#/">← Stanice</a></p>`,
    `<h1>${escapeHtml(station.name)}</h1>`,
    quality ? qualityBadge(quality) : "",
    latest ? latestPanel(latest) : "<p>Zatím žádná měření.</p>",
    stepLinks(station.id, step, days),
    periodLinks(station.id, step, days),
    csvUrl ? `<p><a href="${escapeHtml(csvUrl)}" download>Stáhnout CSV</a></p>` : "",
    ...charts,
  ].join("");
}
