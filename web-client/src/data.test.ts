import { expect, test } from "bun:test";
import { ApiError, dataClient, type Fetch } from "./index.ts";

function fake(status: number, body: unknown) {
  const calls: string[] = [];
  const fetchImpl: Fetch = async (input) => {
    calls.push(input);
    return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
  };
  return { calls, fetchImpl };
}

test("series builds the query from the range and the page", async () => {
  const { calls, fetchImpl } = fake(200, { station_id: "praha", points: [], total: 0, offset: 0, limit: 10 });
  const page = await dataClient("http://api/", fetchImpl).series("praha", {
    start: "2026-11-01T00:00:00Z",
    limit: 10,
  });
  expect(page.total).toBe(0);
  expect(calls).toEqual(["http://api/stations/praha/series?start=2026-11-01T00%3A00%3A00Z&limit=10"]);
});

test("station ids are escaped in the path", async () => {
  const { calls, fetchImpl } = fake(200, {});
  await dataClient("http://api", fetchImpl).latest("a/b");
  expect(calls).toEqual(["http://api/stations/a%2Fb/latest"]);
});

test("an error status throws ApiError with the API's detail", async () => {
  const { fetchImpl } = fake(404, { detail: "unknown station x" });
  const error = await dataClient("http://api", fetchImpl)
    .station("x")
    .catch((e: unknown) => e);
  expect(error).toBeInstanceOf(ApiError);
  expect((error as ApiError).status).toBe(404);
  expect((error as ApiError).message).toBe("HTTP 404: unknown station x");
});

test("csv download address", () => {
  expect(dataClient("http://api/").csvUrl("praha", { start: "2026-11-01T00:00:00Z" })).toBe(
    "http://api/stations/praha/series.csv?start=2026-11-01T00%3A00%3A00Z",
  );
});
