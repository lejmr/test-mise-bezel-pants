import { expect, test } from "bun:test";
import { failure, stationList } from "./views.ts";

const praha = { id: "praha", name: "Praha-Libuš", latitude: 50, longitude: 14.4, elevation_m: 302 };

test("each station links to its page", () => {
  const html = stationList([praha]);
  expect(html).toContain('<a href="#/station/praha">Praha-Libuš</a>');
  expect(html).toContain("302 m");
});

test("no stations", () => {
  expect(stationList([])).toContain("Žádná data");
});

test("failure is escaped", () => {
  expect(failure("<x>")).toContain("&#60;x&#62;");
});
