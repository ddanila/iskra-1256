// Feed the same absolute deadlines at a different worker cadence.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
const read = file => readFileSync(new URL("../build/" + file, import.meta.url));
const game = ["cascade", "sokoban", "maze", "game2048", "laser", "xonix", "junkyard", "seabattle", "chess", "chess4", "chessrom", "video", "journey", "eclipse"].find(name => name === process.argv[2]);
const film = game === "eclipse";
const folder = film ? "animation/eclipse" : game === "journey" ? "video/journey" : game;
const tape = film || game === "journey" ? read(folder + "/" + game + ".tap") : undefined;
const workload = game ?? "motion";
if (process.argv[2] === "geometry") {
  for (const variant of ["reference", "packed", "procedural"]) {
    const dir = "cascade/geometry/" + variant;
    await check(JSON.parse(read(dir + "/workload.json")), JSON.parse(read(dir + "/game.json")));
  }
  process.exit(0);
}
// This program is a ROM that takes the place of П7.
const native = game === "chessrom";
const program = film || native ? JSON.parse(read(folder + "/workload.json")) : JSON.parse(read("workloads.json"))[workload];
const expected = JSON.parse(read(game ? folder + "/game.json" : "functional/motion.json"));
await check(program, expected);

async function check(program, expected) {
  const { instance: { exports: cpu } } = await WebAssembly.instantiate(read("browser/iskra.wasm"));
  cpu._initialize();
  assert.equal(cpu.configure(program.ramKiB), 0);
  if (program.rom) {
    const image = Buffer.from(program.rom, "base64"), half = image.length / 2;
    assert.equal(half, 16384);
    new Uint8Array(cpu.memory.buffer, cpu.own_rom(), half).set(image.subarray(0, half));
    new Uint8Array(cpu.memory.buffer, cpu.own_valid(), half).set(image.subarray(half));
    cpu.use_own_rom(1);
  }
  if (tape) {
    assert.equal(cpu.mount(tape.length), 0);
    new Uint8Array(cpu.memory.buffer, cpu.tape_data(), tape.length).set(tape);
  }
  assert.equal(cpu.advance(-1, 0), 0);
  for (const token of program.contacts) assert.equal(cpu.advance(parseInt(token, 16), 0), 0);
  let next = 17000;
  function until(tick) {
    while (next < tick) {
      assert.equal(cpu.live_until(next), 0);
      next += 17000;
    }
    assert.equal(cpu.live_until(tick), 0);
  }
  for (const [ms, code] of program.events) {
    until(ms * 10000);
    assert.equal(cpu.live_key(code), 1);
  }
  if (film) {
    const cells = read(folder + "/frames.bin");
    const checkpoints = JSON.parse(read(folder + "/checkpoints.json"));
    assert.equal(cells.length, checkpoints.length * 256);
    for (const [index, [tick, steps]] of checkpoints.entries()) {
      until(tick);
      assert.equal(cpu.live_steps(), steps);
      for (let y = 0; y < 8; ++y) {
        const pos = index * 256 + y * 32;
        assert.deepEqual(Buffer.from(cpu.memory.buffer, cpu.cells() + 64 * y, 32),
          cells.subarray(pos, pos + 32), "frame " + index + " row " + y);
      }
    }
    console.log("Matched " + checkpoints.length + " completed frames.");
  }
  until(program.durationMs * 10000);
  if (tape) assert.equal(cpu.tape_position(), tape.length);
  assert.deepEqual({
    ticks: cpu.live_ticks(), steps: cpu.live_steps(), pc: cpu.pc(), x: cpu.x(), y: cpu.y(),
    armed: cpu.live_keys() & 1, ready: cpu.live_keys() >> 1,
    cells: Buffer.from(cpu.memory.buffer, cpu.cells(), 1024).toString("hex"),
    writes: cpu.live_writes()
  }, expected);
  assert.equal(cpu.advance(-4, 0), 0);
  assert.equal(cpu.advance(-2, 0), 0);
  assert.equal(cpu.live_ticks(), 0);
  console.log("Timed keyboard, screen and retirement counts agree with the native model.");
}

const { research: buildRevision, core, sha256 } = JSON.parse(read("browser/machine.json"));
let research = buildRevision;
if (native) {
  const dirty = execFileSync("git", ["status", "--porcelain", "--", "examples/fast/chess", "tools/fast"], { encoding: "utf8" });
  if (dirty) console.log("Commit the program before publishing it.");
  research = execFileSync("git", ["rev-parse", "HEAD"], { encoding: "utf8" }).trim();
} else if (game === "video" || tape) {
  // A prebuilt machine may predate the listing it just ran.
  assert.equal(createHash("sha256").update(read("browser/iskra.wasm")).digest("hex"), sha256);
  research = execFileSync("git", ["rev-parse", "HEAD"], { encoding: "utf8" }).trim();
  const listing = execFileSync("git", ["show", research + ":software/" + game + ".txt"], { encoding: "utf8" });
  assert.deepEqual(listing.trimEnd().split("\n").filter(line => !line.startsWith("; ©")), program.lines);
}
writeFileSync(new URL("../build/browser/" + (game ?? "live") + ".json", import.meta.url),
  JSON.stringify({ research, core, sha256, credit: program.credit, lines: program.lines, contacts: program.contacts, ramKiB: program.ramKiB, edition: native ? program.edition : undefined, rom: program.rom, tape: tape?.toString("base64") }) + "\n");
