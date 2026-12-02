import { expect, test } from "bun:test";
import { parseRoute, startOf } from "./route.ts";

test("station page with and without a step", () => {
  expect(parseRoute("#/station/praha")).toEqual({ page: "station", id: "praha", step: 0, days: 0 });
  expect(parseRoute("#/station/a%2Fb?step=60&days=7")).toEqual({
    page: "station",
    id: "a/b",
    step: 60,
    days: 7,
  });
  expect(parseRoute("#/station/x?days=-1")).toEqual({ page: "station", id: "x", step: 0, days: 0 });
});

test("anything else is the list", () => {
  expect(parseRoute("")).toEqual({ page: "stations" });
  expect(parseRoute("#/nowhere")).toEqual({ page: "stations" });
});

test("start of the last days", () => {
  const now = new Date("2026-11-08T12:00:00Z");
  expect(startOf(7, now)).toBe("2026-11-01T12:00:00.000Z");
  expect(startOf(0, now)).toBeUndefined();
});
