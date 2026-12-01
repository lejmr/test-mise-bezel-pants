/** A line chart as an SVG string: one series of (time, value) points, gaps where a value is missing. */
export interface ChartPoint {
  time: string;
  value: number | null;
  marked?: boolean;
}

export interface ChartOptions {
  width?: number;
  height?: number;
  padding?: number;
}

export function lineChart(points: ChartPoint[], options: ChartOptions = {}): string {
  const { width = 640, height = 200, padding = 24 } = options;
  const present = points.filter((p): p is ChartPoint & { value: number } => p.value !== null);
  if (present.length === 0) {
    return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="no data"></svg>`;
  }
  const times = points.map((p) => Date.parse(p.time));
  const t0 = Math.min(...times);
  const t1 = Math.max(...times);
  const values = present.map((p) => p.value);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const x = (t: number) => padding + ((t - t0) / (t1 - t0 || 1)) * (width - 2 * padding);
  const y = (v: number) => height - padding - ((v - lo) / (hi - lo || 1)) * (height - 2 * padding);

  // A missing value ends the current line; the next present value starts a new one.
  const segments: string[] = [];
  let current: string[] = [];
  for (const p of points) {
    if (p.value === null) {
      if (current.length) segments.push(current.join(" "));
      current = [];
      continue;
    }
    current.push(`${current.length ? "L" : "M"}${x(Date.parse(p.time)).toFixed(1)},${y(p.value).toFixed(1)}`);
  }
  if (current.length) segments.push(current.join(" "));

  const marks = present
    .filter((p) => p.marked)
    .map(
      (p) =>
        `<circle class="marked" cx="${x(Date.parse(p.time)).toFixed(1)}" cy="${y(p.value).toFixed(1)}" r="3"/>`,
    );
  const paths = segments.map((d) => `<path d="${d}" fill="none" stroke="currentColor"/>`);
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${present.length} values">${paths.join("")}${marks.join("")}</svg>`;
}
