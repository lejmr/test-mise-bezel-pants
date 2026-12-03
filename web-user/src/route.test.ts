import { expect, test } from "bun:test";
import { parseRoute } from "./route.ts";

test("station page with and without a step", () => {
  expect(parseRoute("#/station/praha")).toEqual({ page: "station", id: "praha", step: 0 });
  expect(parseRoute("#/station/a%2Fb?step=60")).toEqual({ page: "station", id: "a/b", step: 60 });
});

test("anything else is the list", () => {
  expect(parseRoute("")).toEqual({ page: "stations" });
  expect(parseRoute("#/nowhere")).toEqual({ page: "stations" });
});
