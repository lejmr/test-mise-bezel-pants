import { escapeHtml } from "./table.ts";

/** The frame of both apps: a header with the app's name and its links, then the page. */
export function layout(app: string, links: [string, string][], body: string): string {
  const nav = links
    .map(([href, label]) => `<a href="${escapeHtml(href)}">${escapeHtml(label)}</a>`)
    .join(" ");
  return `<header><strong>${escapeHtml(app)}</strong> <nav>${nav}</nav></header>${body}`;
}
