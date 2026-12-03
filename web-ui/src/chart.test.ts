import { expect, test } from "bun:test";
import { lineChart } from "./chart.ts";

const at = (h: number, value: number | null, marked = false) => ({
  time: `2026-11-01T${String(h).padStart(2, "0")}:00:00Z`,
  value,
  marked,
});

test("one path through all present points", () => {
  const svg = lineChart([at(0, 1), at(1, 2), at(2, 3)]);
  expect(svg.match(/<path /g)?.length).toBe(1);
  expect(svg).toContain('aria-label="3 values"');
});

test("a missing value splits the line", () => {
  expect(lineChart([at(0, 1), at(1, null), at(2, 3), at(3, 4)]).match(/<path /g)?.length).toBe(2);
});

test("marked points get a circle", () => {
  expect(lineChart([at(0, 1), at(1, 2, true)]).match(/<circle /g)?.length).toBe(1);
});

test("no data", () => {
  expect(lineChart([at(0, null)])).toContain('aria-label="no data"');
});

test("first point at the left padding, highest value at the top padding", () => {
  const svg = lineChart([at(0, 1), at(1, 5)], { width: 100, height: 50, padding: 10 });
  expect(svg).toContain("M10.0,40.0 L90.0,10.0");
});
