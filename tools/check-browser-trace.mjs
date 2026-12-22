// Compare contact boundaries and every field of the native journey with WASM.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";

const corpus = JSON.parse(readFileSync("firmware/audit-runs.json"));
const module = new WebAssembly.Module(readFileSync("build/browser/trace.wasm"));
const dir = mkdtempSync(join(tmpdir(), "iskra-trace-"));
try {
  for (const [image, id] of [["p7", "p7-311"], ["p7", "p7-365"], ["trainer", "instant-letters"]]) {
    const run = corpus[image].find(r => r.id === id);
    const trainer = image === "trainer";
    const rom = trainer ? "build/trainer/rom.bin" : "build/functional/p7.bin";
    const file = join(dir, id);
    execFileSync("build/functional/terminal", [rom, join(dirname(rom), "valid.bin")], {
      env: { ISKRA_RAM_KIB: String(run.ramKiB), ISKRA_PRINTER: file + ".paper",
        ISKRA_JOURNEY: file, ...(trainer ? {ISKRA_TRAINER:"1"} : {}) },
      input: run.contacts.join(" "), stdio: ["pipe", "ignore", "pipe"],
    });
    const cpu = new WebAssembly.Instance(module).exports;
    cpu._initialize();
    const address = cpu.start(Number(trainer), run.ramKiB);
    assert.ok(address);
    assert.equal(cpu.contact(0), -1);
    const expected = readFileSync(file, "utf8").trimEnd().split("\n");
    let line = 0, contacts = 0;
    for (;;) {
      const n = cpu.batch();
      assert.ok(n >= 0);
      if (!n) {
        if (contacts === run.contacts.length) break;
        const key = parseInt(run.contacts[contacts++], 16);
        assert.equal(expected[line++], "K " + key);
        assert.equal(cpu.contact(key), 0);
        continue;
      }
      const words = new Uint32Array(cpu.memory.buffer, address, n);
      for (let i = 0; i < n;) {
        const size = words[i++];
        assert.equal(words.subarray(i, i + size).join(" "), expected[line++], id + " line " + line);
        i += size;
      }
    }
    assert.equal(line, expected.length);
    assert.equal(line - contacts, run.retired);
    console.log(id, run.retired, "native and WASM rows matched");
  }
} finally {
  rmSync(dir, {recursive:true, force:true});
}
