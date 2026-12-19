import test from "node:test";
import assert from "node:assert/strict";
import { decode, describe, next, replay } from "./reader.mjs";
import { checkEditor } from "./editor-algorithms.mjs";

test("branch after store still sees the XOR result", () => {
  const rom = Uint8Array.from([32, 0, 192, 45, 7]);
  const code = {
    0: decode(0, rom, 2),
    2: decode(2, rom, 1),
    3: decode(3, rom, 2),
  };
  const steps = [
    [0, 2, 0, 0, 256, 0, 0],
    [2, 3, 0, 256, 256, 0, 0, 1, 32, 255, 0, 0],
    [3, 7, 0, 256, 256, 0, 0],
  ];
  replay(steps, code, rom, (i, ram, d, writer) => {
    if (i === 2) assert.equal(writer, 0);
  });
  steps[2][1] = 5;
  assert.throws(() => replay(steps, code, rom), /exit state/);
  steps[1][11] = 1;
  assert.throws(() => replay(steps, code, rom), /RAM/);
});

test("operands, continuation and selector wrap within a page", () => {
  const rom = new Uint8Array(16384);
  rom[0x12ff] = 47;
  rom[0x1200] = 0x45;
  assert.equal(next(0x12ff, 2), 0x1201);
  assert.equal(decode(0x12ff, rom, 2).addr, 0x1245);
  rom.set([48, 3, 0x54]);
  const code = { 0: decode(0, rom, 2) };
  const row = [0, 0x354, 3, 0, 0, 0, 0, 2, 0x54];
  replay([row], code, rom);
  row[7] = 3;
  assert.throws(() => replay([row], code, rom), /table slot/);
});

test("high nibbles are right justified and indirect stores use PAGE", () => {
  const d = decode(0, [0xe9], 1);
  assert.equal(
    describe(d, "[cursor]").line,
    "RAM[PAGE:A1].high ← low(ACC)   ACC ← 0",
  );
  assert.equal(describe(d, "[cursor]").note, "cursor = A1");
});

test("the first transfer ends the entry contract and STORE preserves the producer", async () => {
  const { segment } = await import("./reader.mjs");
  const rom = [0x8d, 0xc4, 0x2d, 6];
  const code = {
    0: decode(0, rom, 1),
    1: decode(1, rom, 1),
    2: decode(2, rom, 2),
  };
  const result = segment(code, 0);
  assert.deepEqual(result.path, [0, 1, 2]);
  assert.deepEqual(result.inputs, ["BD", "ACC"]);
  assert.ok(result.writes.includes("B4"));
  assert.equal(code[2].addr, 6);
});

test("S108 interrupts only after the idle loop and preserves the previous successor", () => {
  const rom = new Uint8Array(16384);
  rom.set([0x30, 0x0f, 0x10]);
  rom.set([0x28, 0x2e, 0x25, 0x24, 0x60, 0x68, 0x2c, 0x10], 0xf10);
  rom.set([0x30, 0x0f, 0], 0x100);
  const steps = [
    [0, 0xf10, 3, 0, 0, 0, 0, 2, 0x10],
    [0xf10, 0xf11, 6, 0, 256, 0, 0, 0, 0, 0],
    [0xf11, 0xf13, 0, 256, 256, 0, 0],
    [0xf13, 0xf15, 0, 256, 0, 0, 0, 0, 0x60, 255, 0, 0],
    [0xf15, 0xf16, 0, 0, 255, 0, 0],
    [0xf16, 0xf10, 0, 255, 0, 0, 0],
    [0x100, 0xf00, 3, 0, 0, 0, 0, 0x102, 0],
  ];
  const code = Object.fromEntries(steps.map(([pc]) => [
    pc, decode(pc, rom, pc === 0xf10 || pc === 0xf15 ? 1 : 2),
  ]));
  const run = (boundary) => replay(steps, code, rom, undefined, [[boundary, "reset"]]);
  run(6);
  assert.throws(() => run(5), /outside idle poll/);
  assert.throws(() => run(7), /Invalid S108/);
  assert.throws(() => replay(steps, code, rom), /entry state/);
  steps[5][1] = 0x100;
  assert.throws(() => run(6), /exit state/);
});

test("EDIT uses the full record length and only the low nibble for text", () => {
  const ram = new Uint8Array(4096);
  const steps = [[0x2830, 0x2832, 0, 28], [0x2832, 0x2833, 4, 80, 5, 0, 0, 0x2850, 5]];
  const verify = () => checkEditor(steps, 0, ram, assert.ok);
  verify();
  // $CC and $CD both emit '(' but only the first consumes five bytes.
  steps[1][8] = 1;
  assert.throws(verify, assert.AssertionError);
  steps[0][3]++;
  steps[1][7]++;
  verify();
  steps[0][0] = 0x297d;
  steps.splice(1, 0, [0x297f]);
  steps[2][7] = 0x2990;
  steps[2][8] = 40;
  steps[0][3] = 0xcd;
  verify();
  steps[0][3] = 0xcc;
  assert.throws(verify, assert.AssertionError);
  steps[2][7]--;
  verify();
});
