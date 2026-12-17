import { project, wasm, formatted, disassemble } from "./toolchain.mjs";
import { native as assembleNative } from "./asm-native.mjs";
import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
const read = (name) =>
  readFileSync(new URL("../build/" + name, import.meta.url));
const { assembly, instructions } = JSON.parse(read("browser/machine.json"));
const {
  instance: { exports: c },
} = await WebAssembly.instantiate(read("browser/iskra.wasm"));
c._initialize();
const bytes = (at, n) => Buffer.from(c.memory.buffer, at, n);
const load = (text, mode = 0, trainer = false, experimental = false) => {
  bytes(c.lab_source(), c.lab_capacity()).write(text + "\0");
  return c.lab_load_mode(mode, trainer, 0, experimental);
};
const state = new Uint32Array(c.memory.buffer, c.lab_state(), 32);
const ram = bytes(c.lab_ram(), 4096);
assert.equal(assembly.length, 19);
for (const { id, source: raw, mode, experimental, files } of assembly) {
  const readFile = (f) => (f === "main.asm" ? raw : files[f]);
  const options = { experimental, lint: true, overlay: mode === "overlay" };
  const a = formatted(
    "main.asm",
    readFile,
    (s) => wasm(c, s, options),
    options,
  );
  const b = project(
    "main.asm",
    readFile,
    (s) => assembleNative(s, options),
    options,
  );
  assert.equal(a.formatted, raw, id);
  delete a.formatted;
  assert.deepEqual(a, b, id);
  const { source } = a;
  const rebuilt = disassemble(a.bytes, a.kind, instructions, {
    ...a,
    experimental,
  });
  if (id === "02-count") assert.match(rebuilt.source, /XORI LIMIT/);
  const result = wasm(c, rebuilt.source, options);
  assert.equal(result.error, undefined, id);
  assert.deepEqual(result.bytes, a.bytes, id);
  assert.deepEqual(result.kind, a.kind, id);
  const overlay = mode === "overlay";
  if (experimental) assert.equal(load(source), -1);
  assert.equal(load(source, overlay ? 2 : 0, false, experimental), 0, id);
  const rom = bytes(c.lab_rom(), 16384);
  const kind = bytes(c.lab_kind(), 16384);
  const map = JSON.parse(read("asm/" + id + ".map.json"));
  const native = read("asm/" + id + ".bin");
  assert.deepEqual(rom, overlay ? read("functional/p7.bin") : native, id);
  for (const addr of Object.keys(map.lines)) {
    assert.equal(kind[addr], 3);
    assert.equal(rom[addr], native[addr]);
  }
  for (let i = 0; i < 2000 && c.pc() !== map.symbols.DONE; i++)
    assert.ok([0, 2].includes(c.lab_step()), id);
  assert.equal(c.pc(), map.symbols.DONE, id);
  c.lab_state();
  switch (id.slice(0, 2)) {
    case "01":
      assert.deepEqual([...state.slice(1, 4)], [0, 1, 1]);
      break;
    case "02":
      assert.equal(ram[32], 10);
      break;
    case "03":
      assert.equal(bytes(c.cells(), 5).toString(), "HELLO");
      break;
    case "04":
      assert.equal(ram[32], 128);
      break;
    case "05":
      assert.equal(ram.readUInt16LE(), 0x132);
      break;
    case "06":
    case "07":
      assert.equal(state[1], 42);
      assert.equal(state[11], 0);
      break;
    case "09":
    case "12":
      assert.equal(state[1], 42);
      assert.equal(state[11], 0);
      break;
    case "10":
      assert.equal(state[5], 7);
      assert.equal(state[1], 0);
      break;
    case "11":
      assert.equal(state[1], 42);
      break;
    case "13":
      assert.equal(ram.readUInt16LE(), 0x132);
      break;
    case "14":
      assert.equal(ram[0], 0x41);
      break;
    case "15":
      assert.equal(ram[0x42], 42);
      break;
    case "16":
      assert.equal(ram[32], 6);
      break;
    case "17":
      assert.equal(bytes(c.cells(), 3).toString(), "***");
      break;
    case "18":
      assert.equal(ram[0x123], 42);
      break;
    case "19":
      assert.equal(state[1], 42);
      break;
    case "08":
      assert.equal(kind[0x216a], 3);
      assert.equal(kind[0x216e], 2);
      break;
  }
}
for (const trainer of [false, true]) {
  const base = read(trainer ? "trainer/rom.bin" : "functional/p7.bin");
  assert.equal(load("invalid", 1, trainer), 0);
  assert.deepEqual(bytes(c.lab_rom(), 16384), base);
  assert.equal(load("ADDI 300", 2, trainer), -1);
  assert.equal(load(".expect 0," + (base[0] ^ 1), 2, trainer), 1);
  assert.deepEqual(bytes(c.lab_rom(), 16384), base);
  assert.equal(load("ADDI 123", 2, trainer), 0);
  assert.equal(c.lab_step(), 0);
  c.lab_state();
  assert.equal(state[1], 123);
  assert.equal(load("", 1, trainer), 0);
  assert.deepEqual(bytes(c.lab_rom(), 16384), base);
}
assert.equal(load(".hole 1"), 0);
assert.equal(c.lab_step(), 3);
for (const [source, stop] of [
  [".byte $38,$40,0", 8],
  [".byte $33", 5],
  [".byte $32", 4],
]) {
  assert.equal(load(source), 0);
  assert.equal(c.lab_step(), stop);
  assert.equal(c.pc(), 0);
}
assert.equal(load("ADDI $FA\nST [7]\n.byte $3E"), 0);
assert.deepEqual([c.lab_step(), c.lab_step(), c.lab_step()], [0, 0, 9]);
console.log(
  "Nineteen assembled ROM lessons and both isolated firmware overlays passed",
);
for (const text of [
  ".ram $40, $41\n.var a,3",
  "JMP nowhere\nBADINSTRUCTION",
  "JMP other\n.org $100\nother: RET",
  ".macro step x\nADDK x\n.endmacro\nSTEP 6",
  '.include "../bad"',
  ".equ a,b\n.equ b,a",
]) {
  const opts = { lint: true, multiple: true };
  const check = (fn) => project("example.asm", () => text, fn, opts).issues;
  assert.deepEqual(
    check((s) => wasm(c, s)),
    check((s) => assembleNative(s)),
  );
}
