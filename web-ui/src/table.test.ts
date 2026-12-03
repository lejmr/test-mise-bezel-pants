import { expect, test } from "bun:test";
import { escapeHtml, table } from "./table.ts";

const columns = [
  { header: "Stanice", cell: (r: { id: string; t: number }) => r.id },
  { header: "°C", cell: (r: { id: string; t: number }) => r.t.toFixed(1), align: "right" as const },
];

test("a row per item and a header", () => {
  const html = table([{ id: "praha", t: 4.5 }], columns);
  expect(html).toContain("<th>Stanice</th>");
  expect(html).toContain('<td class="num">4.5</td>');
});

test("cells are escaped", () => {
  expect(table([{ id: "<b>x</b>", t: 1 }], columns)).toContain("&#60;b&#62;x&#60;/b&#62;");
  expect(escapeHtml(`"'&`)).toBe("&#34;&#39;&#38;");
});

test("an empty table says so across all columns", () => {
  expect(table([], columns)).toContain('<td colspan="2">Žádná data</td>');
});

test("a column can link", () => {
  const linked = [
    { header: "Stanice", cell: (r: { id: string }) => r.id, href: (r: { id: string }) => `#/s/${r.id}` },
  ];
  expect(table([{ id: "praha" }], linked)).toContain('<td><a href="#/s/praha">praha</a></td>');
});

test("a column can be a button", () => {
  const columns = [
    {
      header: "",
      cell: () => "Schválit",
      button: (r: { id: number }) => ({ action: "approve", id: String(r.id) }),
    },
  ];
  expect(table([{ id: 7 }], columns)).toContain(
    '<td><button data-action="approve" data-id="7">Schválit</button></td>',
  );
});
