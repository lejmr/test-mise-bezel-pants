import { expect, test } from "bun:test";
import { session } from "./session.ts";
import { loginForm, stationTable } from "./views.ts";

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
