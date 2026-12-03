export const UNITS: Record<string, string> = {
  temp_c: "°C",
  humidity_pct: "%",
  wind_ms: "m/s",
  precip_mm: "mm",
  dew_point_c: "°C",
  heat_index_c: "°C",
  apparent_c: "°C",
};

export const LABELS: Record<string, string> = {
  temp_c: "Teplota",
  humidity_pct: "Vlhkost",
  wind_ms: "Vítr",
  precip_mm: "Srážky",
  dew_point_c: "Rosný bod",
  heat_index_c: "Pocitová teplota",
  apparent_c: "Zdánlivá teplota",
};

/** A value with its unit, "–" when missing; one decimal unless told otherwise. */
export function formatValue(variable: string, value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  const unit = UNITS[variable] ?? "";
  const number = value.toFixed(digits).replace("-0.0", "0.0");
  return unit === "%" ? `${number} %` : `${number} ${unit}`.trim();
}

/** An ISO time as local "d. m. HH:MM" in the given time zone (Europe/Prague by default). */
export function formatTime(iso: string, timeZone = "Europe/Prague"): string {
  const parts = new Intl.DateTimeFormat("cs-CZ", {
    timeZone,
    day: "numeric",
    month: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date(iso));
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "";
  return `${get("day")}. ${get("month")}. ${get("hour")}:${get("minute")}`;
}
