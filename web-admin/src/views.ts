import type { Station } from "@wx/client";
import { escapeHtml, table } from "@wx/ui";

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
