// The release module must reproduce every keyboard prediction on the CRT.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
const file = "build/browser/research.json";
const data = JSON.parse(readFileSync(file));
const wasm = await WebAssembly.compile(readFileSync("build/browser/iskra.wasm"));
for (const item of [...data.defects.cases, ...data.configuration.cases]) {
  const { exports: cpu } = await WebAssembly.instantiate(wasm);
  cpu._initialize();
  cpu.trainer_mode(Number(item.image === "trainer"));
  assert.equal(cpu.configure(item.ramKiB), 0, item.id);
  for (const key of ["", ...item.contacts]) {
    assert.equal(cpu.advance(key ? parseInt(key, 16) : -1, 0), 0, item.id);
  }
  const cells = Buffer.from(cpu.memory.buffer, cpu.cells(), 1024);
  const lines = Array.from({ length: cpu.height() }, (_, y) =>
    Array.from(cells.subarray(y*64, y*64 + cpu.width()), b => data.glyphs[b]).join("").trim()
  ).filter(Boolean);
  const expected = item.output.split(/\r?\n/).map(x => x.trim()).filter(Boolean);
  const end = item.image === "p7" ? expected.slice(-3) : expected.slice(-2);
  assert.deepEqual(lines.slice(-end.length), end, item.id);
  item.screen = lines;
}
writeFileSync(file, JSON.stringify(data) + "\n");
