// Feed the same absolute deadlines at a different worker cadence.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
const read = file => readFileSync(new URL("../build/" + file, import.meta.url));
const game = ["cascade", "sokoban", "maze", "game2048", "laser"].find(name => name === process.argv[2]);
const workload = game ?? "motion";
if (process.argv[2] === "geometry") {
  for (const variant of ["reference", "packed", "procedural"]) {
    const dir = "cascade/geometry/" + variant;
    await check(JSON.parse(read(dir + "/workload.json")), JSON.parse(read(dir + "/game.json")));
  }
  process.exit(0);
}
const program = JSON.parse(read("workloads.json"))[workload];
const expected = JSON.parse(read(game ? game + "/game.json" : "functional/motion.json"));
await check(program, expected);

async function check(program, expected) {
  const { instance: { exports: cpu } } = await WebAssembly.instantiate(read("browser/iskra.wasm"));
  cpu._initialize();
  assert.equal(cpu.configure(program.ramKiB), 0);
  assert.equal(cpu.advance(-1, 0), 0);
  for (const token of program.contacts) assert.equal(cpu.advance(parseInt(token, 16), 0), 0);
  let next = 17000;
  for (const [ms, code] of [...program.events, [program.durationMs]]) {
    while (next < ms * 10000) {
      assert.equal(cpu.live_until(next), 0);
      next += 17000;
    }
    assert.equal(cpu.live_until(ms * 10000), 0);
    if (code !== undefined) assert.equal(cpu.live_key(code), 1);
  }
  assert.deepEqual({
    ticks: cpu.live_ticks(), steps: cpu.live_steps(), pc: cpu.pc(), x: cpu.x(), y: cpu.y(),
    armed: cpu.live_keys() & 1, ready: cpu.live_keys() >> 1,
    cells: Buffer.from(cpu.memory.buffer, cpu.cells(), 1024).toString("hex"),
    writes: cpu.live_writes()
  }, expected);
  assert.equal(cpu.advance(-4, 0), 0);
  assert.equal(cpu.advance(-2, 0), 0);
  assert.equal(cpu.live_ticks(), 0);
  console.log("Timed keyboard, screen and retirement counts agree with native P7.");
}

const { research, core, sha256 } = JSON.parse(read("browser/machine.json"));
writeFileSync(new URL("../build/browser/" + (game ?? "live") + ".json", import.meta.url),
  JSON.stringify({ research, core, sha256, lines: program.lines, contacts: program.contacts }) + "\n");
