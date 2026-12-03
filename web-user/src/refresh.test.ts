import { expect, test } from "bun:test";
import { keepFresh } from "./refresh.ts";

test("renders on the interval only while visible", async () => {
  let calls = 0;
  const doc = { visibilityState: "visible" as DocumentVisibilityState, addEventListener: () => {} };
  const stop = keepFresh(async () => void calls++, 0.01, doc);
  await Bun.sleep(120);
  doc.visibilityState = "hidden";
  const seen = calls;
  await Bun.sleep(120);
  stop();
  expect(seen).toBeGreaterThanOrEqual(2);
  expect(calls).toBe(seen);
});

test("renders when the page becomes visible again", () => {
  let calls = 0;
  let listener = () => {};
  const doc = {
    visibilityState: "hidden" as DocumentVisibilityState,
    addEventListener: (_: string, l: () => void) => {
      listener = l;
    },
  };
  const stop = keepFresh(async () => void calls++, 60, doc as never);
  doc.visibilityState = "visible";
  listener();
  stop();
  expect(calls).toBe(1);
});
