import type { AuditEntry, QcReport, QueueItem, Station, StationFlag } from "@wx/client";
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

const KIND_LABEL: Record<string, string> = {
  step: "skok",
  spike: "špička",
  flatline: "zamrzlé čidlo",
  range: "mimo klima stanice",
};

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

export function queueTable(queue: QueueItem[]): string {
  return table(
    queue,
    [
      { header: "Čas", cell: (q) => formatTime(q.time) },
      { header: "Veličina", cell: (q) => LABELS[q.variable] ?? q.variable },
      { header: "Naměřeno", cell: (q) => formatValue(q.variable, q.original), align: "right" },
      { header: "Návrh", cell: (q) => formatValue(q.variable, q.proposed), align: "right" },
      { header: "Kontroly", cell: (q) => q.kinds.map((k) => KIND_LABEL[k] ?? k).join(", ") },
      { header: "", cell: () => "Schválit", button: (q) => ({ action: "approve", id: String(q.id) }) },
      { header: "", cell: () => "Zamítnout", button: (q) => ({ action: "reject", id: String(q.id) }) },
    ],
    "Žádné korekce ke schválení",
  );
}

export function stationAdmin(
  station: Station,
  flags: StationFlag[],
  report: QcReport | null = null,
  queue: QueueItem[] = [],
): string {
  const id = escapeHtml(station.id);
  return [
    '<p><a href="#/">← Stanice</a></p>',
    `<h1>${escapeHtml(station.name)}</h1>`,
    `<p><button data-action="qc" data-station="${id}">Spustit kontrolu kvality</button> `,
    `<button data-action="propose" data-station="${id}">Navrhnout korekce</button></p>`,
    report
      ? `<p>Zkontrolováno ${report.checked} měření, podezřelých hodnot: ${report.flags.length}.</p>`
      : "",
    "<h2>Ke schválení</h2>",
    queue.length
      ? `<p><button data-action="approve-all" data-station="${id}">Schválit vše (${queue.length})</button></p>`
      : "",
    queueTable(queue),
    "<h2>Příznaky</h2>",
    flagTable(flags),
  ].join("");
}

const ACTION_LABEL: Record<string, string> = { approved: "schváleno", rejected: "zamítnuto" };

export function auditPage(entries: AuditEntry[]): string {
  return `<h1>Rozhodnutí</h1>${table(
    entries,
    [
      { header: "Čas", cell: (e) => formatTime(e.at) },
      { header: "Korekce", cell: (e) => `#${e.correction_id}`, align: "right" },
      { header: "Rozhodnutí", cell: (e) => ACTION_LABEL[e.action] ?? e.action },
    ],
    "Zatím žádná rozhodnutí",
  )}`;
}

export function failure(message: string): string {
  return `<p role="alert">Akce se nepovedla: ${escapeHtml(message)}</p><p><a href="#/">Zpět</a></p>`;
}
