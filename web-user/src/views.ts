import type { Point, Quality, Station } from "@wx/client";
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
    stepLinks(station.id, step),
    ...charts,
  ].join("");
}
