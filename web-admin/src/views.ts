import type { QcReport, Station, StationFlag } from "@wx/client";
import { escapeHtml, formatTime, formatValue, LABELS, table } from "@wx/ui";

export function loginForm(error = ""): string {
  return [
    "<h1>Správa měření</h1>",
    error ? `<p role="alert">${escapeHtml(error)}</p>` : "",
    '<form data-action="login"><label>Token operátora <input name="token" type="password" required></label>',
    "<button>Přihlásit</button></form>",
  ].join("");
}

export function stationTable(stations: Station[]): string {
  return `<h1>Stanice</h1>${table(stations, [
    { header: "Stanice", cell: (s) => s.name, href: (s) => `#/station/${encodeURIComponent(s.id)}` },
    { header: "Id", cell: (s) => s.id },
  ])}<p><button data-action="logout">Odhlásit</button></p>`;
}

const KIND_LABEL: Record<string, string> = { step: "skok", spike: "špička", flatline: "zamrzlé čidlo" };

export function flagTable(flags: StationFlag[]): string {
  return table(
    flags,
    [
      { header: "Čas", cell: (f) => formatTime(f.time) },
      { header: "Veličina", cell: (f) => LABELS[f.variable] ?? f.variable },
      { header: "Hodnota", cell: (f) => formatValue(f.variable, f.value), align: "right" },
      { header: "Kontroly", cell: (f) => f.kinds.map((k) => KIND_LABEL[k] ?? k).join(", ") },
    ],
    "Nic podezřelého",
  );
}

export function stationAdmin(station: Station, flags: StationFlag[], report: QcReport | null = null): string {
  return [
    '<p><a href="#/">← Stanice</a></p>',
    `<h1>${escapeHtml(station.name)}</h1>`,
    `<p><button data-action="qc" data-station="${escapeHtml(station.id)}">Spustit kontrolu kvality</button></p>`,
    report
      ? `<p>Zkontrolováno ${report.checked} měření, podezřelých hodnot: ${report.flags.length}.</p>`
      : "",
    "<h2>Příznaky</h2>",
    flagTable(flags),
  ].join("");
}
