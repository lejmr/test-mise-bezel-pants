import { expect, test } from "bun:test";
import type { QueueItem, StationFlag } from "@wx/client";
import { parseRoute } from "./route.ts";
import { session } from "./session.ts";
import { auditPage, failure, flagTable, loginForm, queueTable, stationAdmin, stationTable } from "./views.ts";

test("login form, with an escaped error", () => {
  expect(loginForm()).toContain('type="password"');
  expect(loginForm("<bad>")).toContain("&#60;bad&#62;");
});

test("stations link to their page", () => {
  const html = stationTable([{ id: "praha", name: "Praha", latitude: 50, longitude: 14, elevation_m: 300 }]);
  expect(html).toContain('<a href="#/station/praha">Praha</a>');
});

test("session keeps the trimmed token until logout", () => {
  const values = new Map<string, string>();
  const store = {
    getItem: (k: string) => values.get(k) ?? null,
    setItem: (k: string, v: string) => void values.set(k, v),
    removeItem: (k: string) => void values.delete(k),
  };
  session.login("  t0ken ", store);
  expect(session.token(store)).toBe("t0ken");
  session.logout(store);
  expect(session.token(store)).toBeNull();
});

const praha = { id: "praha", name: "Praha", latitude: 50, longitude: 14, elevation_m: 300 };
const flag: StationFlag = {
  station_id: "praha",
  time: "2026-11-01T05:00:00Z",
  variable: "temp_c",
  value: 25,
  kinds: ["step", "spike"],
};

test("flags in Czech", () => {
  const html = flagTable([flag]);
  expect(html).toContain("<td>Teplota</td>");
  expect(html).toContain("skok, špička");
  expect(flagTable([])).toContain("Nic podezřelého");
});

test("station admin page with a QC report", () => {
  const html = stationAdmin(praha, [flag], { station_id: "praha", checked: 48, flags: [flag] });
  expect(html).toContain('data-action="qc" data-station="praha"');
  expect(html).toContain("Zkontrolováno 48 měření, podezřelých hodnot: 1.");
});

test("routes", () => {
  expect(parseRoute("#/station/praha")).toEqual({ page: "station", id: "praha" });
  expect(parseRoute("#/")).toEqual({ page: "stations" });
});

const item: QueueItem = {
  id: 3,
  station_id: "praha",
  time: "2026-11-01T05:00:00Z",
  variable: "temp_c",
  original: 25,
  proposed: 5.1,
  status: "pending",
  kinds: ["spike", "step"],
  severity: 2019.9,
};

test("queue shows the measured and the proposed value", () => {
  const html = queueTable([item]);
  expect(html).toContain('<td class="num">25.0 °C</td><td class="num">5.1 °C</td>');
  expect(queueTable([])).toContain("Žádné korekce ke schválení");
});

test("station admin page offers proposals and shows the queue", () => {
  const html = stationAdmin(praha, [], null, [item]);
  expect(html).toContain('data-action="propose" data-station="praha"');
  expect(html).toContain("5.1 °C");
});

test("each queued correction can be approved or rejected", () => {
  const html = queueTable([item]);
  expect(html).toContain('<button data-action="approve" data-id="3">Schválit</button>');
  expect(html).toContain('<button data-action="reject" data-id="3">Zamítnout</button>');
});

test("audit in Czech", () => {
  const html = auditPage([{ correction_id: 3, action: "approved", at: "2026-11-01T09:00:00Z" }]);
  expect(html).toContain("<td>schváleno</td>");
  expect(html).toContain('<td class="num">#3</td>');
  expect(parseRoute("#/audit")).toEqual({ page: "audit" });
});

test("failure is escaped", () => {
  expect(failure("<x>")).toContain("&#60;x&#62;");
});

test("approve all only when something is queued", () => {
  expect(stationAdmin(praha, [], null, [item])).toContain('data-action="approve-all" data-station="praha"');
  expect(stationAdmin(praha, [], null, [])).not.toContain("approve-all");
});
