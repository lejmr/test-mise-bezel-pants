// one fetch function per GET endpoint: bun scripts/generate.ts openapi.json out.ts
const [input, output] = process.argv.slice(2);
const spec = await Bun.file(input).json();
const lines = ["// generated from openapi.json, do not edit", ""];
for (const [path, ops] of Object.entries<any>(spec.paths).sort()) {
  if (!ops.get) continue;
  const params = [...path.matchAll(/\{(\w+)\}/g)].map((m) => m[1]);
  const name = ops.get.summary.toLowerCase().replace(/ (\w)/g, (_: string, c: string) => c.toUpperCase());
  const url = path.replace(/\{(\w+)\}/g, "${encodeURIComponent($1)}");
  const args = ["base: string", ...params.map((p) => `${p}: string`)].join(", ");
  lines.push(`export async function ${name}(${args}): Promise<unknown> {`);
  lines.push(`  return (await fetch(\`\${base}${url}\`)).json();`);
  lines.push("}", "");
}
await Bun.write(output, lines.join("\n"));
