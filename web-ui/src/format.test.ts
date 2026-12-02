import { describe, expect, test } from "bun:test";
import { formatTime, formatValue } from "./format.ts";

describe("formatValue", () => {
  test("adds the unit and one decimal", () => {
    expect(formatValue("temp_c", 4.46)).toBe("4.5 °C");
    expect(formatValue("wind_ms", 3)).toBe("3.0 m/s");
  });
  test("puts a space before percent", () => {
    expect(formatValue("humidity_pct", 81)).toBe("81.0 %");
  });
  test("missing is a dash", () => {
    expect(formatValue("temp_c", null)).toBe("–");
    expect(formatValue("temp_c", undefined)).toBe("–");
    expect(formatValue("temp_c", Number.NaN)).toBe("–");
  });
  test("negative zero is zero", () => {
    expect(formatValue("temp_c", -0.01)).toBe("0.0 °C");
  });
});

describe("formatTime", () => {
  test("shows Prague time", () => {
    expect(formatTime("2026-11-01T10:00:00Z")).toBe("1. 11. 11:00");
    expect(formatTime("2026-07-01T10:00:00Z")).toBe("1. 7. 12:00");
  });
  test("another time zone", () => {
    expect(formatTime("2026-11-01T10:00:00Z", "UTC")).toBe("1. 11. 10:00");
  });
});
