import { expect, test } from "bun:test";
import { adminClient, type Fetch } from "./index.ts";

test("changes are POSTs with the bearer token", async () => {
  const seen: [string, RequestInit | undefined][] = [];
  const fetchImpl: Fetch = async (input, init) => {
    seen.push([input, init]);
    return new Response(JSON.stringify({ id: 7, status: "approved" }), { status: 200 });
  };
  const decided = await adminClient("http://admin", "t0ken", fetchImpl).approve(7);
  expect(decided.status).toBe("approved");
  const [href, init] = seen[0]!;
  expect(href).toBe("http://admin/corrections/7/approve");
  expect(init?.method).toBe("POST");
  expect(new Headers(init?.headers).get("authorization")).toBe("Bearer t0ken");
});

test("the queue of one station", async () => {
  const seen: string[] = [];
  const fetchImpl: Fetch = async (input) => {
    seen.push(input);
    return new Response("[]", { status: 200 });
  };
  expect(await adminClient("http://admin", "t", fetchImpl).queue("praha")).toEqual([]);
  expect(seen).toEqual(["http://admin/corrections/queue?station_id=praha"]);
});

test("approve all of one station and one check", async () => {
  const seen: string[] = [];
  const fetchImpl: Fetch = async (input) => {
    seen.push(input);
    return new Response(JSON.stringify({ approved: 2 }), { status: 200 });
  };
  expect((await adminClient("http://admin", "t", fetchImpl).approveAll("praha", "spike")).approved).toBe(2);
  expect(seen).toEqual(["http://admin/corrections/approve-all?station_id=praha&kind=spike"]);
});
