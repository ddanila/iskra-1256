import test from "node:test";
import { predictQuotient } from "./quotient-algorithms.mjs";
import assert from "node:assert/strict";
import { decode, describe, next, replay } from "./reader.mjs";
import { checkTransfer } from "./transfer-algorithms.mjs";
import { checkEditor } from "./editor-algorithms.mjs";
import { checkCapacity } from "./capacity-algorithms.mjs";
import { checkCall } from "./call-algorithms.mjs";
import { checkDeclaration } from "./declaration-algorithms.mjs";
import { checkDebug } from "./debug-algorithms.mjs";
import { checkLink } from "./link-algorithms.mjs";
import { compareContacts } from "./keyboard-algorithms.mjs";

test("a write beyond installed RAM disappears at the next read", () => {
  const rom = Uint8Array.from([0x23, 16, 0x3f, 0x23, 0x21, 0xf8, 0xb8]);
  const code = {};
  for (const pc of [0, 2, 3, 5, 6])
    code[pc] = decode(pc, rom, pc === 0 || pc === 3 ? 2 : 1);
  const page = 16 << 11;
  const steps = [
    [0, 2, 0, 0, 16, 0, 0],
    [2, 3, 0, 16, page, 0, 0],
    [3, 5, 0, page, page + 33, 0, 0],
    [5, 6, 0, page + 33, page, 0, 0, 0, 24, 255, 0, 0, 3, 4096, 255, 0, 33],
    [6, 7, 0, page, page, 0, 0, 0, 24, 255, 0, 0, 2, 4096, 255, 0, 0],
  ];
  replay(steps, code, rom, undefined, [], 4096);
  assert.throws(
    () => replay(steps, code, rom, undefined, [], 8192),
    /installed memory/,
  );
  steps[4][12] = 0;
  assert.throws(
    () => replay(steps, code, rom, undefined, [], 4096),
    /installed memory/,
  );
});

test("the register bit may change a keypad address but not its result", () => {
  const key = (n) => ({
    keys: [[0, n]],
    steps: [[0xe6c, 0xe6e, 4, n, 48, 0, 0, 0xe00 + n, 48]],
  });
  const primary = key(0),
    shifted = key(128);
  const replace = { "00": "80" };
  compareContacts(primary, shifted, replace);
  assert.throws(
    () => compareContacts(primary, key(1), replace),
    /substitution/,
  );
  shifted.steps[0][8] = 49;
  assert.throws(() => compareContacts(primary, shifted, replace), /leaked/);
});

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

test("the signature test compares counts modulo sixteen before taking the error exit", () => {
  const ram = new Uint8Array(256);
  ram[0x44] = 0xd1;
  ram[0x4e] = 1;
  const steps = Array.from({length: 8}, () => []);
  steps[0] = [0x2fb6, 0x29f8, 1, 0];
  steps[7] = [0x2fb8, 0x2f97, 0, 0xff];
  const verify = () => checkTransfer(steps, 0, ram, assert.ok);
  verify();
  ram[0x4e] = 2;
  assert.throws(verify, assert.AssertionError);
  steps[7] = [0x2fb8, 0x2fba, 0, 0x300];
  verify();
  ram[0x4e] = 17;
  steps[7] = [0x2fb8, 0x2f97, 0, 0x20f];
  verify();
});

test("a compound statement restores a descending three-byte jump frame", () => {
  const ram = new Uint8Array(256);
  ram[0x44] = 0x11;
  ram.set([1, 1], 0x66);
  ram.set([0, 0xf1], 0x6c);
  ram.set([0, 0xd0], 0x72);
  const write = (pc, a, v) => [pc, 0, 0, 0, 0, 0, 0, 1, a, 255, 0, v];
  const steps = [
    [0x375c, 0x375d, 0, 0], [], write(0x375f, 30, 1), [],
    [0x3761, 0x3763], [], write(0x3764, 30, 0),
    write(0x223f, 0x100, 0xf1), write(0x223f, 0xff, 0), write(0x223f, 0xfe, 0x21),
    [0x3761, 0x376f], write(0x20a5, 0x6a, 0), write(0x20ab, 0x6b, 0xd0),
  ];
  const verify = () => checkTransfer(steps, 0, ram, assert.ok);
  verify();
  steps[9][11] = 0x22;
  assert.throws(verify, assert.AssertionError);
});

test("advance_pointer_two propagates the increment carry alone", () => {
  const ram = new Uint8Array(256);
  ram.set([0xff, 0xbe], 0x6a);
  const steps = [
    [0x2000, 0x2002, 0, 128], [0x2002, 0x2003, 0, 62, 0, 0, 0, 1, 0x6b, 255, 190, 63],
    [0x2003, 0x2005], [], [0x2008, 0x2009, 0, 255, 0, 0, 0, 1, 0x6a, 255, 255, 0],
  ];
  const verify = () => checkTransfer(steps, 0, ram, assert.ok);
  verify();
  steps[2][1] = 0x2006;
  assert.throws(verify, assert.AssertionError);
  ram[0x6b] = 127;
  steps[1][11] = 0;
  verify();
  steps[4][11] = 1;
  assert.throws(verify, assert.AssertionError);
});

test("the trainer stack comparison sets W2 when the low bytes meet", () => {
  const ram = new Uint8Array(256);
  ram.set([15, 243], 0x66);
  ram.set([15, 243], 0x6c);
  const steps = Array.from({length: 11}, () => []);
  steps[0] = [0x2200, 0x2202, 0, 0];
  steps[5] = [0x2208, 0x220e];
  steps[10] = [0x2214, 0x225a, 2, 512];
  const verify = () => checkCapacity(false, steps, 0, ram, assert.ok);
  verify();
  steps[10][3] = 0;
  assert.throws(verify, assert.AssertionError);
  ram[0x6d]--;
  steps[10][3] = 255;
  verify();
  ram[0x6c]++;
  assert.throws(verify, assert.AssertionError);
  steps[5][1] = 0x220a;
  steps[8] = [0x220d, 0x225a, 2, 513];
  verify();
});

test("П7 accepts equal cursors and distinguishes the two cleanup sites", () => {
  const ram = new Uint8Array(256);
  ram[45] = ram[43] = 1;
  ram[31] = ram[26] = 45;
  const steps = Array.from({length: 10}, () => []);
  steps[0] = [0x2a00, 0x2a01, 0, 0];
  steps[2] = [0x2a02, 0x2a06];
  steps[6] = [0x2a09, 0x2a0b];
  steps[9] = [0x2a0d, 0x2a11];
  const verify = () => checkCapacity(true, steps, 0, ram, assert.ok);
  verify();
  ram[31]--;
  assert.throws(verify, assert.AssertionError);
  steps[9][1] = 0x2a0f;
  verify();
  ram[45] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[2][1] = 0x2a04;
  verify();
});

test("adding four pages to the editor end saturates at $0E00", () => {
  const ram = new Uint8Array(256);
  const write = (pc, a, v) => [pc, 0, 0, 0, 0, 0, 0, 1, a, 255, 0, v];
  ram.set([13, 255], 0x6a);
  const steps = [
    [0x26eb, 0x26ed, 0, 0], write(0x26ed, 0x6a, 17), [], [],
    [0x26f2, 0x26f6], [], write(0x26f8, 0x6a, 14), write(0x26fa, 0x6b, 0),
    write(0x20a5, 0x82, 14), write(0x20ab, 0x83, 0),
  ];
  const verify = () => checkCapacity(false, steps, 0, ram, assert.ok);
  verify();
  steps[7][11] = 255;
  assert.throws(verify, assert.AssertionError);
  ram[0x6a] = 9;
  steps[1][11] = 13;
  steps[4][1] = 0x26f4;
  steps.splice(5, 3);
  assert.throws(verify, assert.AssertionError);
  steps[5][11] = 13;
  steps[6][11] = 255;
  verify();
});

test("the decimal prefix guard rejects 220 before multiplying", () => {
  const ram = new Uint8Array(256);
  const steps = Array.from({ length: 20 }, () => []);
  const write = (addr, x) => [1, addr, 255, 0, x];
  ram[0x43] = 21;
  ram[47] = 57;
  steps[0] = [0x2549, 0x254a, 0, 0];
  steps[2] = write(32, 9);
  steps[4] = write(24, 21);
  steps[7] = [0x2553, 0x2555];
  steps[10] = write(24, 42);
  steps[17] = write(0x43, 219);
  steps[18] = [0x2560, 0x2562, 0, 0];
  steps[19] = [0x2562, 0x250f];
  const verify = () => checkDeclaration(steps, 0, ram, assert.ok);
  verify();
  steps[17][4] = 218;
  assert.throws(verify, assert.AssertionError);
  steps[17][4] = 219;
  steps[18][3] = 512;
  assert.throws(verify, assert.AssertionError);
  ram[0x43] = 22;
  ram[47] = 48;
  steps[2] = write(32, 0);
  steps[4] = write(24, 22);
  steps[7][1] = 0x25df;
  steps.length = 8;
  verify();
  ram[47] = 47;
  steps[2] = write(32, 255);
  assert.throws(verify, assert.AssertionError);
});

test("one repetition still writes all four bytes and leaves the cursor in place", () => {
  const ram = new Uint8Array(256);
  ram[7] = 0x30;
  ram[0x48] = ram[0x7f] = 1;
  ram[0x44] = 16;
  ram[0x5b] = 6;
  ram.set([1, 2], 0x74);
  const steps = [
    [0x3c73, 0x33c9, 1, 0],
    [0x3e55, 1, 258, 255, 0, 48],
    [0x3e55, 1, 259, 255, 0, 0],
    [0x3e55, 1, 260, 255, 0, 0],
    [0x3e83, 1, 261, 255, 0, 0],
    [0x33d9, 0x3c75],
    [0x3c75],
    [0x3c77, 1, 72, 255, 1, 0],
    [0x3c78],
    [0x3c7a],
    [0x3c7b, 0x3c7d],
    [0x3c7d, 0x2025],
    [0x3c7f, 0x3c02],
  ];
  const verify = () => checkDeclaration(steps, 0, ram, assert.ok);
  verify();
  steps[4][5] = 1;
  assert.throws(verify, assert.AssertionError);
  steps[4][5] = 0;
  steps[10][1] = 0x3c81;
  assert.throws(verify, assert.AssertionError);
  ram[0x48] = 2;
  steps[7][5] = 1;
  steps[11] = [0x3c81, 0x3fc0];
  steps[12] = [0x3c83, 0x3c73];
  verify();
});

test("statement function exit sets $33 and uses the cleared ACC at $3A25", () => {
  const ram = new Uint8Array(256);
  ram[0x44] = 16;
  const steps = Array.from({ length: 13 }, () => []);
  steps[0] = [0x3a2e, 0x3f91, 1, 0];
  steps[5] = [0x3f93, 0x3fa9];
  steps[8] = [0x3a31, 1, 51, 255, 0, 1];
  steps[9] = [0x3a33, 0x3a25];
  steps[10] = [0x3a25, 1, 59, 255, 128, 0];
  steps[12] = [0x3a29, 0x3371, 1, 62];
  const verify = () => checkDeclaration(steps, 0, ram, assert.ok);
  verify();
  steps[10][5] = 1;
  assert.throws(verify, assert.AssertionError);
  steps[10][5] = 0;
  steps[12][3] = 60;
  assert.throws(verify, assert.AssertionError);
});

test("a skipped block restores the stack from the two bytes before its link", () => {
  const ram = new Uint8Array(4096);
  ram[0x75] = 0xf3;
  ram.set([1, 0x8b, 0, 0xf3], 0xf1);
  const steps = [
    [0x38ed, 0x38ef, 0, 0],
    [0x38ef, 0x2964, 1, 0x37],
    [0x2807, 1, 0x6c, 255, 1, 0],
    [0x2811, 1, 0x6d, 255, 49, 0xf3],
    [0x221c, 1, 0x67, 255, 249, 0x8b],
    [0x2225, 1, 0x66, 255, 15, 1],
    [0x203b, 1, 0x6d, 255, 241, 0xf3],
  ];
  const verify = () => checkTransfer(steps, 0, ram, assert.ok);
  verify();
  ram[0xf2] = 0x8a;
  assert.throws(verify, assert.AssertionError);
});

test("a local array bound admits a built-in across the marker", () => {
  const ram = new Uint8Array(256);
  const steps = [[0x3100, 0x3101, 0, 0], [, 0x3111], [], [, 0x3114], [], [], [, 0x312f, 0, 3]];
  const verify = () => checkCall(steps, 0, ram, assert.ok);
  ram[45] = 32;
  ram[39] = 2;
  verify();
  ram[39] = 1;
  steps[6][3] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[6][1] = 0x3119;
  verify();
  ram[45] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[3][1] = 0x3119;
  verify();
});

test("only the low count digit matters for passing a nullary function", () => {
  const ram = new Uint8Array(256);
  const steps = [[0x2add, 0x2adf, 0, 0], [], [, 0x2ae3], [], [], [, 0x2ae9], [], [], [, 0x2aee]];
  const verify = () => checkCall(steps, 0, ram, assert.ok);
  ram[58] = 128;
  ram[81] = 4;
  ram[78] = 16;
  verify();
  ram[78]++;
  assert.throws(verify, assert.AssertionError);
  steps[8][1] = 0x2ada;
  verify();
  ram[81] = 2;
  assert.throws(verify, assert.AssertionError);
  steps[5][1] = 0x2ada;
  verify();
});

test("a built-in through a formal uses the saved count before tracing", () => {
  const ram = new Uint8Array(256);
  const steps = [[0x350f, 0x3510, 0, 0], [, 0x351a], [], [], [, 0x3552, 0, 1],
    [, 0x36ed], [], [, 0x2148, 0, 0x33], [, 0x36f7]];
  const verify = () => checkCall(steps, 0, ram, assert.ok);
  ram[68] = 0x1c;
  verify();
  ram[42] = 1;
  assert.throws(verify, assert.AssertionError);
  steps[1][1] = 0x3512;
  verify();
  ram[78] = 1;
  steps[4][3] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[4][1] = 0x3518;
  verify();
  ram[0x58] = 1;
  assert.throws(verify, assert.AssertionError);
  steps[8][1] = 0x36f3;
  verify();
});

test("an equal priority assignment restores both bytes after a page crossing", () => {
  const ram = new Uint8Array(256);
  ram[0x66] = 15;
  ram[67] = 2;
  ram[77] = 1;
  const steps = [
    [0x3bee, 0x3bf0, 0, 0], [], [, 0x3bfd],
    [0x3bfd, 0x395b, 3, 0, 0, 0, 0, 0x3bff, 0x5b],
    [0x395b, 0x2064], [0x205c, 1, 103, 255, 0, 255], [0x2062, 1, 102, 255, 15, 14],
    [0x395f, 0, 3, 1, 0, 0, 0, 0x3962],
  ];
  const verify = () => checkCall(steps, 0, ram, assert.ok);
  verify();
  steps[6][5] = 15;
  assert.throws(verify, assert.AssertionError);
  steps[6][5] = 14;
  ram[77] = 2;
  assert.throws(verify, assert.AssertionError);
});

test("FORTRAN END enters RETURN via the saved priority and continuation", () => {
  const ram = new Uint8Array(256);
  const steps = [
    [0x386c, 0x386e, 0, 0], [], [, 0x380b],
    [0x3872, 0x3598, 3, 0, 0, 0, 0, 0x3874, 0x98], [],
    [0x3599, 1, 67, 255, 0, 1], [, 0x3943], [], [0x3944, 1, 77, 255, 1, 2], [, 0x3950],
  ];
  const verify = () => checkCall(steps, 0, ram, assert.ok);
  verify();
  ram[56] = 0x80;
  assert.throws(verify, assert.AssertionError);
  steps[2][1] = 0x3872;
  verify();
  steps[8][5] = 1;
  assert.throws(verify, assert.AssertionError);
});

test("the name counter checks nibble carry before the byte can wrap", () => {
  const ram = new Uint8Array(256);
  ram[0x43] = 15;
  const steps = [
    [0x24f0, 0x24f2, 0, 0, 15],
    [0x24f2, 0x24f3, 0, 15, 256, 0, 0, 1, 0x43, 255, 15, 16],
    [0x24f3, 0x24c4],
  ];
  const verify = () => checkDebug(steps, 0, ram, assert.ok);
  verify();
  steps[1][4] = 512;
  assert.throws(verify, assert.AssertionError);
  steps[1][4] = 256;
  steps[2][1] = 0x24f5;
  assert.throws(verify, assert.AssertionError);
});

test("marked assignment compares the class under the stack marker", () => {
  const ram = new Uint8Array(256);
  ram[0x67] = 0xe9;
  ram[0x3b] = 0x80;
  ram[0x3c] = 0x20;
  const steps = [
    [0x24b2, 0x24b4, 0, 0], [], [, 0x24b8],
    [0x24bc, 1, 0x20, 255, 0, 0], [], [], [], [, 0x24c4],
  ];
  const verify = () => checkDebug(steps, 0, ram, assert.ok);
  verify();
  ram[0xea] = 0x20;
  steps[3][5] = 0x20;
  assert.throws(verify, assert.AssertionError);
  steps[7][1] = 0x2411;
  verify();
  ram[0x3b] = 0;
  assert.throws(verify, assert.AssertionError);
});

test("DEBUG uses the stored execution class and restores the literal byte", () => {
  const ram = new Uint8Array(256);
  ram[0x40] = 0x75;
  ram[0x52] = 7;
  ram[0x58] = 2;
  const steps = [
    [0x292b, 0, 0, 0], [], [, 0x2931], [], [], [, 0x293a], [],
    [0x293c, 1, 0x18, 255, 0, 0x75], [],
    [0x293f, 0x2951, 3, 7, 0, 0, 0, 0x2948, 0x51],
  ];
  const verify = () => checkDebug(steps, 0, ram, assert.ok);
  verify();
  steps[9][7] = 0x2947;
  assert.throws(verify, assert.AssertionError);
  steps[9][7] = 0x2948;
  ram[0x33] = 1;
  assert.throws(verify, assert.AssertionError);
});

test("an empty comment and one ending on the following page both keep the cursor", () => {
  const ram = new Uint8Array(256);
  ram[0x6b] = ram[0x6f] = 0xba;
  const steps = [
    [0x36ce, 0, 0, 0],
    [0x36d0, 0x2082, 1, 0x42],
    [0x36d2, 0x3651, 0, 1],
  ];
  const verify = () => checkDebug(steps, 0, ram, assert.ok);
  verify();
  ram[0x6e] = 1;
  ram[0x6f] = 0x18;
  assert.throws(verify, assert.AssertionError);
  steps[2][3] = 255;
  verify();
  steps[2][1] = 0x36d4;
  assert.throws(verify, assert.AssertionError);
});

test("a word after the directory uses code for both length and address", () => {
  const ram = new Uint8Array(256);
  const length = [
    [0xb6f, 0xb71, 0, 0xfe],
    [0xb71, 0xb72, 4, 0xb3, 0xee, 0, 0, 0xbb3, 0xee],
    [0xb72, 0xce9, 2, 0xee],
  ];
  checkLink(length, 0, ram, assert.ok);
  length[1][7] = 0xbb1;
  assert.throws(() => checkLink(length, 0, ram, assert.ok), assert.AssertionError);
  ram[38] = 0xfe;
  const offset = [
    [0xbb2, 0xbb4, 0, 0], [], [, 0xbb7], [],
    [0xbb8, 1, 41, 255, 0, 1], [], [],
    [0xbbb, 0xbbc, 4, 0xfd, 1, 0, 0, 0xbfd, 1],
    [0xbbc, 0xcec, 2, 1],
  ];
  checkLink(offset, 0, ram, assert.ok);
  offset[4][5] = 0;
  assert.throws(() => checkLink(offset, 0, ram, assert.ok), assert.AssertionError);
});

test("integer conversion in a sum depends on both operand types", () => {
  const ram = new Uint8Array(256);
  ram[91] = 12;
  ram[34] = 3;
  const steps = [
    [0x33da, 0x33dc, 0, 0], [], [, 0x33df], [], [],
    [0x33e3, 1, 61, 255, 0, 0], [], [], [, 0x33ea], [],
    [0x33ec, 1, 32, 255, 0, 12], [], [], [], [, 0x33f3],
  ];
  const verify = () => checkLink(steps, 0, ram, assert.ok);
  verify();
  ram[34] = 0x8c;
  assert.throws(verify, assert.AssertionError);
  steps[14][1] = 0x33f4;
  verify();
  ram[68] = 16;
  assert.throws(verify, assert.AssertionError);
  steps[5][5] = 16;
  steps[8][1] = 0x33f3;
  verify();
  ram[61] = 16;
  assert.throws(verify, assert.AssertionError);
  steps[2][1] = 0x33f3;
  verify();
  ram[68] = 0;
  verify();
});

test("the header is written even when the next address is the stack", () => {
  const ram = new Uint8Array(512);
  ram[7] = 255;
  ram[34] = 0x21;
  ram[91] = 6;
  ram[0x66] = ram[0x6c] = 1;
  ram[0x67] = 4;
  const steps = [
    [0x3ebe, 0x3ebf, 0, 0], [0x3ebf, 1, 33, 255, 0, 0x21], [],
    [0x3e55, 1, 256, 255, 0, 255], [0x3e55, 1, 257, 255, 0, 0],
    [0x3e55, 1, 258, 255, 0, 0], [0x223f, 1, 259, 255, 0, 0x21],
    [0x225a, 0x225d], [0x225d, 0x20ed],
  ];
  const verify = () => checkLink(steps, 0, ram, assert.ok);
  verify();
  steps[6][5] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[6][5] = 0x21;
  ram[0x67]++;
  assert.throws(verify, assert.AssertionError);
  steps[7][1] = 0x225c;
  steps[8] = [0x3edd, 0x330b, 2, 0];
  verify();
});

test("the alternate CALL uses the bank and the class offsets use two write masks", async () => {
  const { checkPosition } = await import("./position-algorithms.mjs");
  const ram = new Uint8Array(256).fill(0xc3);
  const stores = [41, 42, 43, 24, 25, 26].map((addr, n) => [
    0x2924+n, 0x2925+n, 0, 1024, 1024, 15, 15,
    1, addr, n<3 ? 255 : 15, 0xc3, n<3 ? 0 : 0xc0,
  ]);
  const call = [0x38b4,0x2924,1,1024,1024,14,15];
  const check = () => {
    checkPosition([call], 0, ram, assert.ok);
    checkPosition(stores, 0, ram, assert.ok);
  };
  check();
  call[1] = 0x924;
  assert.throws(check);
  call[1] = 0x2924;
  stores[3][9] = 255;
  assert.throws(check);
  stores[3][9] = 15;
  stores[3][11] = 0;
  assert.throws(check);
});

test("a dispatch must read the selected slot even when neighbors agree", async () => {
  const { checkPosition } = await import("./position-algorithms.mjs");
  const ram = new Uint8Array(256);
  const dispatch = [0x2919,0x29be,3,0,0,3,3,0x291b,0xbe];
  checkPosition([dispatch], 0, ram, assert.ok);
  dispatch[7]++;
  assert.throws(() => checkPosition([dispatch], 0, ram, assert.ok));
});

test("repeated cassette delay rows preserve all retirement numbers", async () => {
  const { expandRows } = await import("./reader.mjs");
  const a = [0x14e8, 0x14ea, 0, 0, 256, 2, 2];
  const b = [0x14ea, 0x14ec, 0, 256, 256, 2, 2];
  const path = expandRows({ steps: [0, 1, 0, 1], rowPool: [a, b] });
  assert.deepEqual(path.steps, [a, b, a, b]);
  assert.equal(path.steps[0], path.steps[2]);
  assert.deepEqual(expandRows({ steps: [a] }).steps, [a]);
  for (const id of [-1, 1, 0.5, "0"])
    assert.throws(() => expandRows({ steps: [0, id], rowPool: [a] }), /step 2/);
});

test("command four picks the cassette reply and retains the data byte", async () => {
  const { checkBlock } = await import("./block-algorithms.mjs");
  const ram = new Uint8Array(4096);
  const rows = [
    [0x1561, 0x1562, 5, 4, 258, 3, 3, 8, 0xa2, 2],
    [0x1562, 0x1564, 0, 258, 2, 3, 3],
    [0x1564, 0x156f, 3, 2, 0, 3, 3, 0x1568, 0x6f],
    [0x156f, 0x1571, 0, 0, 0, 3, 3],
    [0x1571, 0x158d, 2, 0, 0, 3, 2],
    [0x158d, 0x158f, 0, 0, 0, 2, 2],
    [0x158f, 0x1590, 7, 0, 0xa2, 2, 2, 8, 0, 0],
    [0x1590, 0x1591, 0, 0xa2, 0, 2, 2, 1, 28, 255, 0, 0xa2],
  ];
  const verify = () => {
    checkBlock(rows, 1, ram, assert.ok);
    checkBlock(rows, 6, ram, assert.ok);
  };
  verify();
  rows[2][7]--;
  assert.throws(verify, assert.AssertionError);
  rows[2][7]++;
  rows[0][8] = 0;
  assert.throws(verify, assert.AssertionError);
});

test("a reply cannot silently reselect the cassette after printing", () => {
  const rom = Uint8Array.from([0x23, 5, 0x27, 0x29, 0xc0, 0x23, 15, 0x29]);
  const rows = [
    [0, 2, 0, 0, 5, 0, 0],
    [2, 3, 7, 5, 0, 0, 0, 0, 0, 5],
    [3, 4, 5, 0, 258, 0, 0, 5, 0, 5],
    [4, 5, 0, 258, 256, 0, 0, 1, 32, 255, 0, 2],
    [5, 7, 0, 256, 15, 0, 0],
    [7, 8, 5, 15, 258, 0, 0, 5, 0, 5],
  ];
  const code = Object.fromEntries(
    rows.map(([pc, next]) => [pc, decode(pc, rom, next - pc)]),
  );
  replay(rows, code, rom);
  rows[5][7] = 8;
  assert.throws(() => replay(rows, code, rom), /selected device/);
});

test("drive readiness takes bit zero from the input latch", async () => {
  const { checkReadyTest, checkBlock } = await import("./block-algorithms.mjs");
  const rom = new Uint8Array(0x2000);
  rom.set(
    [0x23, 15, 0x29, 0x27, 0xf1, 0xb1, 0x21, 1, 0x2c, 0x5d, 1, 0x15, 0x3b],
    0x1f51,
  );
  checkReadyTest(rom);
  for (const address of [0x1f54, 0x1f58, 0x1f59]) {
    rom[address] ^= 1;
    assert.throws(() => checkReadyTest(rom), /Readiness input/);
    rom[address] ^= 1;
  }
  const ram = new Uint8Array(4096);
  ram[27] = 1;
  const rows = [
    [0x1f53, 0x1f54, 5, 15, 258, 5, 5, 5, 0, 0],
    [0x1f54, 0x1f55, 7, 258, 256, 5, 5, 5, 0, 2],
    [0x1f55, 0x1f56, 0, 256, 256, 5, 5, 1, 25, 255, 9, 0],
    [0x1f56, 0x1f57, 0, 256, 0, 5, 5, 0, 25, 255, 0, 0],
    [0x1f57, 0x1f59, 0, 0, 256, 5, 5],
    [0x1f59, 0x1f5b, 0, 256, 256, 5, 5],
  ];
  const verify = () => checkBlock(rows, 2, ram, assert.ok);
  verify();
  ram[27] = 0;
  assert.throws(verify, assert.AssertionError);
  rows[0][7] = 8;
  verify();
  rows[5][1] = 0x1f5d;
  assert.throws(verify, assert.AssertionError);
});

test("the keyboard RET takes the newest word in the wrapping slot", async () => {
  const { savedCall } = await import("./wait-algorithms.mjs");
  const calls = Array.from({length: 16}, (_, k) => [
    0x1100 + 2*k, 0x0f10, 1, 0, 0, k, (k + 1) & 15,
  ]);
  const steps = [...calls, [0x2294, 0x0f10, 1, 0, 0, 0, 1],
    [0x15f9, 0x2296, 2, 0, 0, 1, 0], [0x2296, 0x1110, 2, 0, 0, 0, 15]];
  assert.equal(savedCall(steps, 17), 0x2294);
  assert.equal(savedCall(steps, 18), 0x111e);
  steps.push([0x15f9, 0x1114, 2, 0, 0, 1, 0]);
  assert.throws(() => savedCall(steps, 19), /No saved return/);
});

test("unequal editor pages use low carry and equal pages use full borrow", async () => {
  const {beforeCursor} = await import("./wait-algorithms.mjs");
  for (let high = 0; high < 256; high++)
    for (let low = 0; low < 256; low++) {
      const cursor = 0x0de8;
      const expected = high === 13 ? low < 232 : (high % 16) <= 13;
      assert.equal(beforeCursor(256 * high + low, cursor), expected);
    }
  assert.equal(beforeCursor(0x0fff, 0x0de8), false);
  assert.equal(beforeCursor(0x1000, 0x0de8), true);
});

test("recording links keep bounded table addresses separate from retired steps", async () => {
  const { recordingLinks } = await import("./recording-links.mjs");
  const prefix = { name: "walk", prefix: { reader: 0x05e6 } };
  const path = { name: "normal" };
  const steps = [[0x05e6, 0x05e7, 4, 0, 0, 0, 0, 0x059b, 7], [0x05e7]];
  const prefixUses = { [0x059b]: [[0, 1, "table"]] };
  function follow(query, i = 0) {
    const link = "https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&" + query;
    const files = [["test.md", "[follow](" + link + "#machine-code)"]];
    recordingLinks("trainer", [prefix, path], files)(i, steps, prefixUses);
  }
  follow("pc=059B&bounded=walk");
  follow("pc=05E6&bounded=walk&step=1");
  follow("pc=05E7&recording=normal&step=2", 1);
  const pair = "pc=05E7&recording=normal&step=2&compareBounded=walk&comparePc=05E6&compareStep=1";
  follow(pair, 0);
  follow(pair, 1);
  for (const broken of [
    pair.replace("compareBounded", "compare"),
    pair.replace("comparePc=05E6", "comparePc=059B"),
    pair.replace("compareStep=1", "compareStep=2"),
    pair.replace("&step=2", ""),
    pair.replace("&compareStep=1", ""),
    pair.replace("walk", "missing"),
  ]) assert.throws(() => follow(broken), /stale recording link/);
  for (const q of ["pc=059B&bounded=walk&step=1", "pc=05E6&recording=walk",
    "pc=05E6&bounded=walk&step=0", "pc=05E6&bounded=missing"])
    assert.throws(() => follow(q), /test.md has a stale recording link/);
  assert.throws(() => follow("pc=05E7&recording=normal&step=1", 1), /stale recording link/);
});

test("the COMMENT comparison distinguishes page equality from equal low digits", () => {
  const ram = new Uint8Array(256);
  ram[0x6b] = 0xbb;
  ram[0x6e] = 0x10;
  ram[0x6f] = 0xbd;
  const steps = [
    [0x36ce, 0x36d0, 0, 0],
    [0x36d0, 0x2082, 1, 0x42],
    [0x36d2, 0x36d4, 0, 0x1f0],
  ];
  const verify = () => checkDebug(steps, 0, ram, assert.ok);
  for (let p = 0xbd; p <= 0xff; ++p) {
    ram[0x6f] = p;
    verify();
  }
  ram[0x6e] = 0x11;
  ram[0x6f] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[2] = [0x36d2, 0x3651, 0, 0xef];
  verify();
});

test("a stale SWITCH index of zero counts the first reference as 255 left", async () => {
  const { checkSelection } = await import("./selection-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram[0x6b] = 0xd5;
  ram[0xd5] = 1;
  const steps = [[0x3b6a, 0x36fb, 1, 0],
    [0x2133, 0x2134, 0, 0, 1, 0, 0, 0, 0xd5, 255, 1, 1], [0x3b6f, 0x3b71],
    [0x3b71], [0x3b72, 0x3b73, 0, 0, 0, 0, 0, 1, 30, 255, 0, 255],
    [0x3b73], [0x3b74, 0x3b76]];
  const verify = () => checkSelection(steps, 0, ram, assert.ok, ram.length);
  verify();
  steps.at(-1)[1] = 0x3b7a;
  assert.throws(verify, assert.AssertionError);
  ram[30] = 1;
  steps[4] = [0x3b72, 0x3b73, 0, 1, 0, 0, 0, 1, 30, 255, 1, 0];
  verify();
});

test("the grammar offset wraps without carrying into the page selector", async () => {
  const { checkGrammar } = await import("./grammar-algorithms.mjs");
  const ram = new Uint8Array(4096);
  const rom = new Uint8Array(16384);
  ram[104] = 2;
  ram[105] = 255;
  rom[0x1800] = 0xb0;
  const steps = [
    [0x1647, 0x1649, 0, 1, 0, 0, 0],
    [0x1649, 1, 32, 255, 0, 0], [0x164a],
    [0x164c, 0x1660, 3, 2, 0, 0, 0, 0x1650],
    [0x1660], [0x1661, 0x183a],
    [0x183a, 0x183b, 4, 0, 0xb0, 1, 1, 0x1800],
    [0x183b, 0x1663], [0x1663, 0x238b, 2, 0xb0, 0xb0, 0, 15],
  ];
  const verify = () => checkGrammar(steps, 0, ram, assert.ok, rom);
  verify();
  steps[6][7] = 0x1900;
  assert.throws(verify, assert.AssertionError);
  steps[6][7] = 0x1800;
  steps[8][4] |= 256;
  assert.throws(verify, assert.AssertionError);
  steps[8][4] = 0xb0;
  steps[8][6] = 0;
  assert.throws(verify, assert.AssertionError);
});

test("FORMAT bit four has opposite polarity in WRITE and GO TO", async () => {
  const { checkConflict } = await import("./conflict-algorithms.mjs");
  const ram = new Uint8Array(4096);
  const steps = [[0x31ea, 0x22c2, 1, 0], [], [], [], [0x31ec, 0x312c, 0, 0, 0]];
  const verify = () => checkConflict(steps, 0, ram, assert.ok, ram.length);
  verify();
  ram[68] = 16;
  assert.throws(verify, assert.AssertionError);
  steps[4][1] = 0x31ee;
  verify();
  steps[0][0] = 0x31fa;
  steps[4] = [0x31fc, 0x312b, 0, 16, 0];
  verify();
  ram[68] = 0;
  assert.throws(verify, assert.AssertionError);
  steps[4][1] = 0x31fe;
  verify();
});

test("the same scanned tag can reject W and admit W+0", async () => {
  const { checkParameter } = await import("./parameter-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram[39] = 5;
  ram[81] = 2;
  const steps = [[0x2add, 0x2adf, 0, 0], [], [0x2ae1, 0x2aee], [], [], [0x2ae7, 0x2ada]];
  const verify = () => checkParameter(steps, 0, ram, assert.ok, ram.length);
  verify();
  ram[58] = 128;
  assert.throws(verify, assert.AssertionError);
  steps[2][1] = 0x2ae3;
  verify();
  steps[5][1] = 0x2aee;
  assert.throws(verify, assert.AssertionError);
});

test("a repeated Boolean is one byte even when the element stride is four", async () => {
  const { checkList } = await import("./list-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram[68] = 33;
  ram[66] = 1;
  ram[72] = ram[127] = 2;
  ram[116] = 1;
  ram[117] = 4;
  ram[91] = 6;
  const steps = [
    [0x3c73, 0x33c9, 1, 0], [0x3f80], [0x223f, 1, 0x104, 255, 255, 1],
    [0x33d9, 0x3c75], [0x3c75], [0x3c77, 1, 72, 255, 2, 1],
    [0x3c78], [0x3c7a], [0x3c7b, 0x3c81], [0x3c81, 0x3fc0], [0x3c83, 0x3c73],
  ];
  const verify = () => checkDeclaration(steps, 0, ram, assert.ok);
  verify();
  steps[2][5] = 0;
  assert.throws(verify, assert.AssertionError);
  const advance = [[0x32e7, 0x32e9, 0, 0], [0x32e9], [0x32eb, 0x32ee],
    [0x203b, 1, 117, 255, 4, 8]];
  const verifyAdvance = () => checkList(advance, 0, ram, assert.ok, ram.length);
  verifyAdvance();
  advance[3][5] = 5;
  assert.throws(verifyAdvance, assert.AssertionError);
});

test("RETURN reuses the operand byte and reads only one digit", async () => {
  const { checkReturn } = await import("./return-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram[28] = 0x50;
  ram[46] = 0x40;
  const rows = [
    [0x2da0, 0x2da1, 0, 0, 0, 0, 0, 0, 0x50, 15, 0, 0],
    [0x2da1, 0x2da2],
    [0x2da2, 0x2da4, 0, 0, 0x40],
    [0x2da4, 0x2daa],
  ];
  const verify = () => checkReturn(rows, 0, ram, assert.ok, ram.length);
  for (let b = 0; b < 256; b++) {
    rows[0][10] = rows[0][11] = ram[0x50] = b;
    rows[0][4] = b & 15;
    verify();
  }
  rows[3][1] = 0x2da6;
  assert.throws(verify, assert.AssertionError);
  rows[3][1] = 0x2daa;
  rows[0][9] = 255;
  assert.throws(verify, assert.AssertionError);
  rows[0][9] = 15;
  rows[0][8] = 0x51;
  assert.throws(verify, assert.AssertionError);
});

test("strict order uses signs, signed scales and all digits, equality replaces pair zero", async () => {
  const { compareFields } = await import("./order-algorithms.mjs");
  const ram = new Uint8Array(256);
  const strict = (reverse = false) => compareFields(ram, false, reverse);
  const equality = () => compareFields(ram, true);
  ram[7] = 0x10;
  ram[15] = 0x10;
  ram[0] = 1;
  assert.deepEqual(strict(), { success: true, index: 0 });
  assert.equal(strict(true).success, false);
  assert.equal(equality().success, true);
  ram[34] = 0x80;
  assert.deepEqual(strict(), { success: false, reason: "sign" });
  assert.deepEqual(equality(), { success: false, index: 0 });
  ram[35] = 0x80;
  assert.equal(strict().success, false);
  ram[34] = 0xff;
  assert.deepEqual(strict(), { success: true, reason: "scale" });
  ram[34] = 0x7f;
  ram[35] = 0;
  assert.deepEqual(strict(), { success: false, reason: "scale" });
  ram[34] = 0;
  ram[2] = 0x19;
  ram[10] = 0x20;
  assert.deepEqual(strict(), { success: false, index: 2 });
  assert.deepEqual(equality(), { success: false, index: 2 });
});

test("subtraction toggles the right sign even if it is already set", async () => {
  const { checkOrder } = await import("./order-algorithms.mjs");
  const ram = new Uint8Array(256);
  ram[34] = 0x82;
  const rows = [[0x3d9f, 0x3da0, 0, 0], [0x3da0],
    [0x3da2, 1, 34, 255, 0x82, 2], [0x3da3, 0x3d97]];
  const verify = () => checkOrder(false, rows, 0, ram, assert.ok);
  verify();
  rows[2][5] = 0x82;
  assert.throws(verify, assert.AssertionError);
  rows[2][5] = 2;
  rows[2][2] = 35;
  assert.throws(verify, assert.AssertionError);
});

test("the carry into the SH/TH test uses the wrapped first sum", async () => {
  const { smallArgument } = await import("./scientific-algorithms.mjs");
  for (let b = 0; b < 256; ++b) {
    const first = ((b & 127) + 0xc0) & 255;
    assert.equal(smallArgument(b), first + 0xc1 < 256);
  }
  assert.ok(smallArgument(0x40) && smallArgument(0xfe));
  assert.ok(!smallArgument(0x7f) && !smallArgument(0xff));
});

test("SH and TH must replace the phase and the byte offset together", async () => {
  const { checkScience } = await import("./scientific-algorithms.mjs");
  for (const p7 of [true, false]) {
    const ram = new Uint8Array(48);
    ram[29] = 5;
    ram[34] = 0x7d;
    const pc = p7 ? 0x3b37 : 0x81;
    const rows = [
      [pc, pc + 2, 0, 1],
      [pc + 2, pc + 3, 0, 26, 0, 0, 0, 1, 28, 255, 19, 26],
      [pc + 3, pc + 5, 0, 0],
      [pc + 5, pc + 6, 0, 202, 0, 0, 0, 1, 37, 255, 165, 202],
    ];
    const check = () => checkScience(p7, rows, 0, ram, assert.ok);
    check();
    rows[1][11] = 25;
    assert.throws(check);
    ram[29] = 3;
    rows[0][3] = 0;
    check();
    ram[34] = 0x7f;
    assert.throws(check);
    ram[34] = 0x40;
    check();
    rows[3][11] = 165;
    assert.throws(check);
  }
});

test("matching streams require the same relative slots, halves and order", async () => {
  const { compareScientificStreams } = await import("./scientific-algorithms.mjs");
  const pair = address => [address === 0x39ca ? 0x39f1 : 0x1f5, 0, 4, 0, 0xca, 0, 0, address, 0xca];
  const comparison = compareScientificStreams();
  comparison.record("p7", "hyper-sh", [pair(0x39ca), [0x39fb, 0, 0, 0, 10]]);
  const rows = [pair(0x1cd), [0x938, 0, 0, 0, 10]];
  comparison.record("trainer", "hyper-sh", rows);
  comparison.verify();
  for (const bad of [[...rows, ...rows], [pair(0x1ce), rows[1]],
    [rows[0], [0x93a, 0, 0, 0, 10]], [rows[0], [0x938, 0, 0, 0, 11]]]) {
    comparison.record("trainer", "hyper-sh-f", bad);
    assert.throws(comparison.verify, /different operations/);
  }
  assert.throws(() => comparison.record("trainer", "hyper-sh", [pair(0x1cd)]));
});

test("the unmarked class takes W2 from the whole byte after restoring the old marker", () => {
  const ram = new Uint8Array(4096);
  ram[0x66] = 0x0f;
  ram[0x67] = 0xe5;
  ram[0xfe5] = 0x80;
  for (const [value, flags] of [[0, 0x0ff], [0x01, 0x300], [0x20, 0x21f]]) {
    ram[0x3c] = value;
    const steps = [
      [0x24c7, 0x2152, 1, 0],
      [0x24c9, 0x24cb, 0, 0x80, 0, 2, 2, 1, 0x3b, 255, 0, 0x80],
      [0x24d1, 0x24d3],
      [0x24d3, 0x24d5],
      [0x24d5, 0x24d6, 0, value, flags],
      [0x24d6, value ? 0x2411 : 0x24d8, 0, flags, 0],
    ];
    const verify = () => checkDebug(steps, 0, ram, assert.ok);
    verify();
    steps.at(-1)[3] ^= 0x200;
    assert.throws(verify, assert.AssertionError);
    steps.at(-1)[3] ^= 0x200;
    steps.at(-1)[1] = value ? 0x24d8 : 0x2411;
    assert.throws(verify, assert.AssertionError);
  }
});

test("a deferred grammar failure sets the flag without overwriting the trial mode", () => {
  const ram = new Uint8Array(256);
  ram[0x35] = 1;
  const steps = [
    [0x2ef9, 0x2efa, 0, 0, 1],
    [0x2efa, 0x2efc, 0, 1, 0, 2, 2, 1, 0x36, 255, 0, 1],
    [0x2efc, 0x2e7c],
  ];
  checkDebug(steps, 0, ram, assert.ok);
  steps[1][8] = 0x35;
  assert.throws(() => checkDebug(steps, 0, ram, assert.ok), assert.AssertionError);
});

test("РГ retains the scale of sixty across both quotient splits", () => {
  const ram = new Uint8Array(48);
  ram[15] = 0x60;
  ram[35] = 1;
  for (const [digits, scale, quotient, remainder, header] of [
    ["2062648062000000", 5, 3437000000000000n, 4480620000000000n, 3],
    ["3437448062000000", 3, 5700000000000000n, 1744806200000000n, 1],
  ]) {
    ram.set(Buffer.from(digits, "hex").reverse());
    ram[34] = scale;
    assert.deepEqual(predictQuotient(ram), {
      remainder, divisor: 600000000000000n, divisorScale: 1,
      left: 0, full: false, header, quotient,
    });
  }
  ram[15] = 0x61;
  assert.throws(() => predictQuotient(ram), /Unexpected divisor/);
  ram[15] = 0x60;
  ram[35] = 2;
  assert.throws(() => predictQuotient(ram), /Unexpected divisor/);
});

test("the loop compares signs only after ruling out a zero difference", async () => {
  const { acceptBound, checkBounds, checkDiagnosticRows } = await import("./bound-algorithms.mjs");
  for (const sign of [0, 128]) {
    assert.equal(acceptBound(0x40, 0, sign), 1);
    assert.equal(acceptBound(0x40, 0x10, sign), Number(!sign));
    for (let b2 = 0; b2 < 256; ++b2) {
      const first = (b2 + sign) & 255;
      assert.equal(acceptBound(b2, 0x10, sign), Number(first + 128 < 256));
    }
  }
  const rom = new Uint8Array(256), readers = {};
  rom.set([85, 86, 56, 84, 84, 84, 80, 82, 56, 56, 83, 81, 56, 56, 78, 77, 76, 76, 79], 56);
  for (let a = 0x38; a <= 0x4a; ++a) readers[a] = [0x59];
  checkDiagnosticRows(rom, { readers });
  delete readers[0x49];
  assert.throws(() => checkDiagnosticRows(rom, { readers }), /49/);
  const steps = [[0x4e, 0x4f, 0, 0], [], [], [0x59, 0x5a, 4, 73, 76, 0, 0, 73, 76]];
  const ram = new Uint8Array(256);
  ram[27] = 0x24;
  checkBounds(steps, 0, ram, assert.ok, rom);
  // Same error number. Its source must still follow A3.high.
  ram[27] = 0x14;
  assert.throws(() => checkBounds(steps, 0, ram, assert.ok, rom));
});

test("grammar fetch uses direct RAM even on the suspended page", async () => {
  const { checkSkip, skipRoute } = await import("./skip-algorithms.mjs");
  const page = 15 << 11;
  const rows = [
    [0x238b, 0x238c, 0, page, page, 14, 14, 1, 24, 255, 2, 0],
    [], [0x238d, 0x238f, 0, page, page, 14, 14, 1, 74, 255, 177, 0],
    [0x238f, 0x2391, 0, page, page, 14, 14, 0, 54, 255, 0, 0],
    [], [0x2392, 0x2359, 0, page + 255, page, 14, 14],
  ];
  const ram = new Uint8Array(4096);
  ram[0xf36] = 1;
  checkSkip(rows, 0, ram, assert.ok);
  rows[5][4] = 0;
  assert.throws(() => checkSkip(rows, 0, ram, assert.ok));
  rows[5][4] = page;
  rows[3][8] = 0xf36;
  assert.throws(() => checkSkip(rows, 0, ram, assert.ok));
  assert.equal(skipRoute(0xb8), 0x23bd);
  assert.equal(skipRoute(0x87), 0x23aa);
  assert.equal(skipRoute(0xf9), 0x237f);
});

test("the skip proof rejects extra entries, new flag writers and a changed column", async () => {
  const { checkSkipGraph } = await import("./skip-algorithms.mjs");
  const rom = new Uint8Array(0x2410), incoming = {}, flags = {}, readers = {};
  for (const [pc, data] of [
    [0x238b, "f0b0254a2436682c59b021e02dbdb021c020802c7fb021102cbdb021202c7f903023bdc1caf5f5f5f57ff57ffa7f7f7f7f7f"],
    [0x23c1, "2435682cfb"],
    [0x23f5, "b0237df06c6c30244baa00b0302409141e181128"],
  ]) rom.set(Buffer.from(data, "hex"), pc);
  function path(...chain) {
    for (let i = 1; i < chain.length; ++i) (incoming[chain[i]] ??= []).push(chain[i-1]);
  }
  path(0x238b, 0x238c, 0x238d, 0x238f, 0x2391, 0x2392, 0x2394, 0x2395,
       0x2397, 0x2399, 0x239a, 0x239c, 0x239e, 0x23a0, 0x23a1, 0x23a3,
       0x23a5, 0x23a6, 0x23a8, 0x23aa, 0x23ab, 0x23f5, 0x23f6, 0x23f8,
       0x23f9, 0x23fa, 0x23fb, 0x2400, 0x2401);
  path(0x23ab, 0x23fa);
  path(0x23ab, 0x23c1, 0x23c3, 0x23c4, 0x23fb);
  for (const pc of [0x2392, 0x2397, 0x239e, 0x23a3, 0x23a8, 0x23c4])
    flags[pc] = [incoming[pc]];
  for (let p = 0x23ad; p <= 0x23bc; ++p) readers[p] = [0x23ab];
  for (const n of [0, 1, 2, 3, 5]) readers[0x2403+n] = [0x2401];
  const proof = () => checkSkipGraph(rom, incoming, flags, readers);
  assert.deepEqual(proof(), [0, 1, 2, 3, 5]);
  incoming[0x23fa].push(0x238b);
  assert.throws(proof, /23FA/);
  incoming[0x23fa].pop();
  flags[0x23c4].push([0x23c1]);
  assert.throws(proof, /23C4/);
  flags[0x23c4].pop();
  rom[0x23b4] = 0xf5;
  assert.throws(proof, /23B4/);
});

test("keyboard state four aliases the error for two through a different byte", async () => {
  const {checkWait} = await import("./wait-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram[47] = 65;
  const rows = [
    [0x0f52, 0x0f54, 0, 0],
    [0x0f54, 0x0f07, 0, 4, 0, 0, 0, 0x0f5a, 7],
    [0x0f07, 0x0f08, 0, 0],
    [0x0f08, 0x0f09, 0, 2],
    [0x0f09, 0x0f0a, 0, 3],
    [0x0f0a, 0x0f0c, 0, 5],
    [0x0f0c, 0x0d82, 0, 26],
  ];
  const run = () => checkWait(rows, 0, ram, assert.ok, ram.length);
  ram[0x31] = 4;
  run();
  rows[1][7] -= 2;
  assert.throws(run, assert.AssertionError);
  rows[1][3] = ram[0x31] = 2;
  run();
  rows[6][3] = 21;
  assert.throws(run, assert.AssertionError);
});

test("FORMAT distinguishes the unused field code from a slash and ASCII", async () => {
  const {checkFormat} = await import("./format-algorithms.mjs");
  const ram = new Uint8Array(4096);
  const verify = (byte, pc, ...targets) => {
    ram[47] = byte;
    const steps = targets.map((dest, n) => [n ? 0 : pc, dest, 0, 0]);
    checkFormat(steps, 0, ram, assert.ok);
  };
  verify(0xed, 0x3417, 0, 0, 0x341c, 0, 0, 0x3421);
  verify(0xc2, 0x3417, 0, 0, 0x341c, 0, 0, 0x3427);
  for (const [code, dest] of [[39, 0x34a7], [41, 0x34ab], [54, 0x34ab]]) {
    verify(code, 0x3417, 0, 0, 0x34a2);
    verify(code, 0x34a2, 0, 0, dest, 0, 0, code === 41 ? 0x34b0 : 0x3415);
  }
  const dispatch = (index, target, slot = 0x342c + index) => {
    ram[47] = 0xc0 + index;
    checkFormat([[0x342a, target, 0, index, 0, 0, 0, slot]], 0, ram, assert.ok);
  };
  dispatch(2, 0x3415);
  dispatch(3, 0x3455);
  assert.throws(() => dispatch(2, 0x3455), assert.AssertionError);
  assert.throws(() => dispatch(2, 0x3415, 0x342f), assert.AssertionError);
});

test("selector $11 uses the RET as an offset and repeats both pointer stores", async () => {
  const {checkGrammar} = await import("./grammar-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram.set([15, 240, 17, 254], 0x66);
  const rows = Array.from({length:28}, () => []);
  rows[0] = [0x1647, 0x1649, 0, 0, 254, 3, 3];
  rows[1] = [0x1649, 0x164a, 0, 254, 0, 3, 3, 1, 32, 255, 0, 254];
  rows[3] = [0x164c, 0x163b, 3, 17, 0, 3, 3, 0x165f, 59];
  rows[4] = [0x163b, 0x163c, 0, 0, 1024];
  rows[5] = [0x163c, 0x20a2, 1, 1024];
  rows[19] = [0x20a5, 0x20a6, 0, 1039, 1024, 4, 4, 1, 102, 255, 15, 15];
  rows[25] = [0x20ab, 0x20ac, 0, 1264, 1024, 4, 4, 1, 103, 255, 240, 240];
  rows[26] = [0x20ac, 0x163e];
  rows[27] = [0x163e, 0x238b, 2, 0, 1024, 3, 2];
  const verify = () => checkGrammar(rows, 0, ram, assert.ok);
  verify();
  for (const [step, field] of [[3, 7], [5, 3], [19, 7], [25, 11], [27, 4]]) {
    rows[step][field] ^= 1;
    assert.throws(verify, assert.AssertionError);
    rows[step][field] ^= 1;
  }
});

test("COMMON can execute the startup records with a separately supplied addend", async () => {
  const {checkGrammar} = await import("./grammar-algorithms.mjs");
  const ram = new Uint8Array(4096);
  ram.set([0x69, 0x68], 25);
  const rows = Array.from({length:86}, () => []);
  rows[0] = [0x1680, 0x1681, 0, 0, 9, 3, 3];
  rows[1] = [0x1681, 0xb0, 1, 9];
  for (const [n, v] of [[4, 0x70], [15, 0x62], [19, 0x5c], [23, 0x56]]) {
    rows[n] = [n === 4 ? 0xb3 : 0xca, 0, 0, 0, 0, 0, 0, 1, 26, 255, 0, v];
    if (n > 4) rows[n+1] = [0xcb, n === 23 ? 0xcd : 0xc7];
  }
  rows[25] = [0xcd, 0x1683, 2, 768, 768];
  rows[26] = [0x1683, 0, 1, 768, 768, 3, 4];
  rows[29] = [3, 0x1640];
  rows[85] = [0xc38, 0xc39, 5, 9, 258, 7, 7, 5, 0, 3];
  const verify = () => checkGrammar(rows, 0, ram, assert.ok);
  verify();
  for (const [step, field] of [[1, 1], [4, 11], [19, 11], [24, 1], [26, 6], [85, 9]]) {
    rows[step][field] ^= 1;
    assert.throws(verify, assert.AssertionError);
    rows[step][field] ^= 1;
  }
});
