import { expect, test } from "bun:test";
import { layout } from "./layout.ts";

test("header with links, then the page", () => {
  const html = layout("Počasí", [["#/", "Stanice"]], "<p>x</p>");
  expect(html).toBe('<header><strong>Počasí</strong> <nav><a href="#/">Stanice</a></nav></header><p>x</p>');
});
