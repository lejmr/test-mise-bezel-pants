/** An HTML table as a string. Every cell is escaped; a column maps a row to its text. */
export interface Column<Row> {
  header: string;
  cell: (row: Row) => string;
  /** The cell links to this address. */
  href?: (row: Row) => string;
  /** The cell is a button with `data-action` and `data-id`, its label is the cell text. */
  button?: (row: Row) => { action: string; id: string };
  align?: "left" | "right";
}

export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

export function table<Row>(rows: Row[], columns: Column<Row>[], empty = "Žádná data"): string {
  const style = (c: Column<Row>) => (c.align === "right" ? ' class="num"' : "");
  const head = columns.map((c) => `<th${style(c)}>${escapeHtml(c.header)}</th>`).join("");
  if (rows.length === 0) {
    return `<table><thead><tr>${head}</tr></thead><tbody><tr><td colspan="${columns.length}">${escapeHtml(empty)}</td></tr></tbody></table>`;
  }
  const content = (c: Column<Row>, r: Row) => {
    const text = escapeHtml(c.cell(r));
    if (c.button) {
      const { action, id } = c.button(r);
      return `<button data-action="${escapeHtml(action)}" data-id="${escapeHtml(id)}">${text}</button>`;
    }
    return c.href ? `<a href="${escapeHtml(c.href(r))}">${text}</a>` : text;
  };
  const body = rows
    .map((r) => `<tr>${columns.map((c) => `<td${style(c)}>${content(c, r)}</td>`).join("")}</tr>`)
    .join("");
  return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}
