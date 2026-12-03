import { expect, test } from "bun:test";
import { failure, periodLinks, qualityBadge, stationList, stationPage, stepLinks } from "./views.ts";

const praha = {
  id: "praha",
  name: "Praha-Libuš",
  latitude: 50,
  longitude: 14.4,
  elevation_m: 302,
  values: 3,
  newest: "2026-11-01T10:00:00Z",
};

test("each station links to its page", () => {
  const html = stationList([praha]);
  expect(html).toContain('<a href="#/station/praha">Praha-Libuš</a>');
  expect(html).toContain("302 m");
  expect(html).toContain("<td>1. 11. 11:00</td>");
});

test("no stations", () => {
  expect(stationList([])).toContain("Žádná data");
});

test("failure is escaped", () => {
  expect(failure("<x>")).toContain("&#60;x&#62;");
});

const point = {
  time: "2026-11-01T10:00:00Z",
  temp_c: 4.5,
  humidity_pct: 81,
  wind_ms: null,
  precip_mm: null,
  dew_point_c: 1.5,
  heat_index_c: 4.5,
  corrected: [],
};

test("station page shows the latest values and a chart", () => {
  const html = stationPage(praha, [point], point);
  expect(html).toContain("<h1>Praha-Libuš</h1>");
  expect(html).toContain("<dt>Rosný bod</dt><dd>1.5 °C</dd>");
  expect(html).toContain("<dt>Vítr</dt><dd>–</dd>");
  expect(html).toContain("<svg");
});

test("station without data", () => {
  expect(stationPage(praha, [], null)).toContain("Zatím žádná měření.");
});

test("the current step is not a link, the others are", () => {
  const nav = stepLinks("praha", 60);
  expect(nav).toContain("<strong>Hodinové průměry</strong>");
  expect(nav).toContain('<a href="#/station/praha">Měření</a>');
  expect(nav).toContain('<a href="#/station/praha?step=360">Šestihodinové průměry</a>');
});

test("quality badge", () => {
  expect(qualityBadge({ station_id: "praha", values: 200, flagged: 4, corrected: 3 })).toContain(
    "3 hodnot opraveno operátorem (1.5 %)",
  );
  expect(qualityBadge({ station_id: "praha", values: 10, flagged: 0, corrected: 0 })).toContain("Bez oprav");
  expect(qualityBadge({ station_id: "praha", values: 0, flagged: 0, corrected: 0 })).toBe("");
});

test("a chart per measured variable, corrected values marked", () => {
  const fixed = { ...point, time: "2026-11-01T11:00:00Z", corrected: ["temp_c"] };
  const html = stationPage(praha, [point, fixed], point);
  expect(html).toContain("<h2>Teplota</h2>");
  expect(html).toContain("<h2>Vlhkost</h2>");
  expect(html).not.toContain("<h2>Vítr</h2>");
  expect(html.match(/<circle /g)?.length).toBe(1);
});

test("period links keep the step", () => {
  const nav = periodLinks("praha", 60, 7);
  expect(nav).toContain("<strong>Týden</strong>");
  expect(nav).toContain('<a href="#/station/praha?step=60&days=1">Den</a>');
  expect(nav).toContain('<a href="#/station/praha?step=60">Vše</a>');
});

test("rain intensity next to the amount", () => {
  const html = stationPage(praha, [], { ...point, precip_mm: 1.5, precip_intensity: "moderate" });
  expect(html).toContain("<dt>Srážky</dt><dd>1.5 mm (mírné)</dd>");
});

test("csv download link", () => {
  const html = stationPage(praha, [], null, 0, null, 0, "http://api/stations/praha/series.csv");
  expect(html).toContain('<a href="http://api/stations/praha/series.csv" download>Stáhnout CSV</a>');
});

test("apparent temperature in the latest values", () => {
  expect(stationPage(praha, [], { ...point, apparent_c: 0.6 })).toContain(
    "<dt>Zdánlivá teplota</dt><dd>0.6 °C</dd>",
  );
});
