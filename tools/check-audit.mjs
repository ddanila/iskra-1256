// Exercise the same cold-start inputs as the DAC coverage panel.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const runs = JSON.parse(readFileSync("firmware/audit-runs.json", "utf8"));
const wasm = await WebAssembly.compile(readFileSync("build/browser/iskra.wasm"));
for (const [image, sessions] of Object.entries(runs)) {
  for (const run of sessions) {
    const { exports: cpu } = await WebAssembly.instantiate(wasm);
    cpu._initialize();
    cpu.trainer_mode(Number(image === "trainer"));
    cpu.adc_demo(Number(!!run.adc));
    assert.equal(cpu.configure(run.ramKiB), 0);
    for (const key of ["", ...run.contacts]) {
      const [code, delay] = key.split("+");
      assert.equal(cpu.advance(code ? parseInt(code, 16) : -1, Number(delay || 0)), 0, run.id);
    }
    if (run.id === "trap-1") {
      const cells = Buffer.from(cpu.memory.buffer, cpu.cells(), 1024);
      const { screenGlyphs } = JSON.parse(readFileSync("build/browser/machine.json"));
      assert.ok(Array.from(cells, b => screenGlyphs[b]).join("").includes("BЫПOЛHEH"));
    }
  }
  console.log(image, sessions.length, "discovery sessions reached keyboard waits in Wasm");
}
