// The same ROM, media, clocks, instruction counts and CRT cells as native.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";
const root = "build/native-video/";
const clips = {
  night: root + "night/",
  local: root + "local/",
  orbit: "build/cinema/orbit/",
  icv4: "build/feasibility/orbit/",
  ram9: "build/feasibility/ram9/",
  full9: "build/feasibility/full9/",
  banked: "build/feasibility/banked/",
};
const clip = clips[process.argv[2] ?? "night"];
assert.ok(clip, "Unknown playback fixture");
const read = name => readFile(clip + name);
const { instance: { exports: m } } = await WebAssembly.instantiate(await readFile(root + "player.wasm"));
m._initialize();
const manifest = JSON.parse(await read("manifest.json"));
const mem = new Uint8Array(m.memory.buffer);
for (const [file, addr] of [["player.rom",m.rom()],["movie.tap",m.media()]]) {
  const bytes = await read(file);
  assert.equal(createHash("sha256").update(bytes).digest("hex"), manifest.sha256[file]);
  mem.set(bytes,addr);
}
const boot = () => assert.equal(m.init(64,manifest.tape),1);
boot();
const lines = (await read("trace.txt")).toString().trim().split("\n");
assert.equal(lines.length,manifest.frames+1);
for (const line of lines) {
  const [ticks,steps,pos,cells] = line.split(" ");
  assert.equal(m.advance(+ticks),1);
  assert.deepEqual([m.ticks(),m.steps(),m.position()],[+ticks,+steps,+pos]);
  assert.equal(Buffer.from(mem.slice(m.cells(),m.cells()+1024)).toString("hex"),cells);
  const lit = mem.slice(m.cells(),m.cells()+1024).some(x => x !== 32);
  assert.equal(mem.slice(m.raster(),m.raster()+12288).some(Boolean), lit);
}
const key = k => assert.equal(m.tap(k),1);
const go = () => m.advance(m.ticks()+2000000);
key(81);
assert.equal(go(),0);
key(81);
assert.equal(go(),1);
key(78);
assert.equal(go(),0);
assert.ok(mem.slice(m.cells(),m.cells()+1024).every(x=>x===32));
key(0);
assert.equal(go(),1);
assert.equal(Buffer.from(mem.slice(m.cells(),m.cells()+1024)).toString("hex"),lines[0].split(" ")[3]);
for (const [ram,len] of [[4,manifest.tape],[64,manifest.tape-256],[64,0],[64,manifest.tape]]) {
  assert.equal(m.init(ram,len),1);
  if (len===manifest.tape && ram===64) mem[m.media()] ^= 1;
  assert.equal(m.advance(Math.max(20000000, manifest.firstTicks + 2000000)),-2);
  assert.equal(mem[m.cells()],69);
}
console.log("Guest playback, controls and loader failures verified");
