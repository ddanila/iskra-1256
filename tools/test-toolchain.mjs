import assert from "node:assert/strict";
import { project, formatted, format, disassemble } from "./toolchain.mjs";
import { native } from "./asm-native.mjs";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
const isa = JSON.parse(
  execFileSync(
    "python3",
    [
      "-c",
      "from tools.assembler import isa; import json;print(json.dumps(isa()))",
    ],
    { stdio: ["ignore", "pipe", "pipe"] },
  ),
);
// Exercise EOF on empty input and on both sides of the old 64 KiB cutoff.
for (const source of ["", "\n", "; comment\n".repeat(8192)]) {
  assert.deepEqual(native(source).defs, []);
}
const build = (source, files = {}, options = {}) => {
  const opts = {
    lint: true,
    multiple: true,
    instructions: isa.map((i) => i.name),
    ...options,
  };
  return project(
    "main.asm",
    (name) => (name === "main.asm" ? source : files[name]),
    (s) => native(s, opts),
    opts,
  );
};
const codes = (...args) => build(...args).issues.map((i) => i.code);
const yes = (code, ...args) =>
  assert.ok(codes(...args).includes(code), args[0]);
const example = readFileSync("firmware/p7.asm", "utf8");
assert.equal(formatted("p7.asm", () => example, native).formatted, example);
for (const line of [
  '.include "../bad"',
  '.include "/bad"',
  '.include "main.asm"',
  ".repeat 20000\n.endrepeat",
  ".macro m\n m\n.endmacro\nm",
  ".if 1\nADD B0",
  ".repeat 2\n.endif",
  ".macro RET\n.endmacro",
])
  yes("E1001", line);
yes("E1001", '.include "a/b.inc"', { "a/b.inc": '.include "../main.asm"' });
const main = '.include "lib/a.inc"\nstart:\nFOO 10, 4\nFOO 42, 3';
const files = {
  "lib/a.inc":
    '.include "b.inc"\n.macro foo value, step\n.local: ADDI value\nADDK step\nBW1 .local\n.endmacro',
  "lib/b.inc": ".equ OK, 2",
};
const res = build(main, files);
assert.deepEqual(
  res.bytes.slice(0, 10),
  [35, 10, 111, 45, 0, 35, 42, 110, 45, 5],
);
assert.equal(res.rows[2].via[0].line, 3);
assert.equal(res.rows[2].file, "lib/a.inc");
const invalid = build(main.replace("10, 4", "10, 6"), files);
assert.equal(invalid.issues[0].line, 4);
assert.equal(invalid.issues[0].via[0].line, 3);
assert.deepEqual(codes("ADDI 256\nJMP missing"), ["E2000", "E2001"]);
yes("E2103", "JMP there\n.org $100\nthere: RET");
yes("E2104", "CALL $2000");
yes("E2200", ".ram $30,$31\n.var a,2\n.var b");
yes("E2001", ".equ a,b\n.equ b,a");
yes("W100", ".equ unused,1");
assert.deepEqual(codes("; lint-disable W100\n.equ unused,1"), []);
yes("W201", "JMP 1");
yes("W202", "JMP done\nADDI 2\ndone: JMP done");
yes("W203", "start: CALL start");
yes("W204", "ADD B0\n.hole 1");
yes("W205", ".org $FF\nADDI 1", {}, { wrap: true });
yes("W206", "BW1 target\nBANK\ntarget: CALL remote\n.org $2100\nremote: RET");
yes("W301", "RET", {}, { overlay: true });
const base = { bytes: [0], kind: [1] };
yes("W302", "RET", {}, { overlay: true, base });
yes("E3002", ".expect $00,1\nRET", {}, { overlay: true, base });
const assembly =
  ".equ VALUE,0b10 << 2\n.if VALUE == 8\n.repeat 2\n.byte VALUE | 1\n.endrepeat\n.else\n.byte 5\n.endif";
assert.deepEqual(build(assembly).bytes.slice(0, 2), [9, 9]);
assert.deepEqual(codes(assembly), []);
const messy = "  start:  addi  ';'  ; пример\n\n\ndone:jmp done";
const tidy = formatted("main.asm", () => messy, native);
assert.equal(
  tidy.formatted,
  "start:\n    ADDI     ';'  ; пример\n\ndone:\n    JMP      done\n",
);
assert.equal(format(tidy.formatted), tidy.formatted);
assert.equal(
  formatted("main.asm", () => ".var bad", native).formatted,
  undefined,
);
// The trainer can read all of an instruction through a dictionary
// lookup, including the TABLE and RET on the text page itself.
{
  const a = build("TABLE\nRET\nADDI $EE\nSUB B6");
  const roles = [5, 5, 5, 6, 5];
  const opts = { ...a, retained: {}, roles };
  const listing = disassemble(a.bytes, a.kind, isa, opts);
  assert.deepEqual(listing.decoded, { 0: "TABLE", 1: "RET", 2: "ADDI $EE", 4: "SUB B6" });
  assert.equal(listing.counts.executed, 4);
  assert.equal(listing.source.match(/executed \+ table/g).length, 4);
  const rebuilt = build(listing.source);
  assert.deepEqual(rebuilt.bytes, a.bytes);
  assert.deepEqual(rebuilt.starts, a.starts);
  const table = disassemble(a.bytes, a.kind, isa, { ...opts, roles: [4, 5, 5, 6, 5] });
  assert.equal(table.decoded[0], undefined);
  const bad = disassemble(a.bytes, a.kind, isa, { ...opts, starts: { ...a.starts, 2: 1 } });
  assert.equal(bad.decoded[2], undefined);
}
// A possible alternate branch entry must not split an observed instruction.
// The operand can also serve as a table slot. Neither fact proves execution.
{
  const a = build("test: BW2 test\nJMP 1");
  const opts = {
    ...a,
    retained: {},
    roles: [1, 6, 1, 2],
    defs: [...a.defs, { type: "label", name: "test_operand", value: 1 }],
  };
  const listing = disassemble(a.bytes, a.kind, isa, opts);
  assert.match(listing.source, /\.equ test_operand, \$0001/);
  assert.equal(listing.decoded[0], "BW2 TEST");
  assert.equal(listing.decoded[2], "JMP test_operand");
  assert.deepEqual(native(listing.source).bytes, a.bytes);
  const conflict = disassemble(a.bytes, a.kind, isa, { ...opts, roles: [1, 3] });
  assert.equal(conflict.decoded[0], undefined);
  assert.deepEqual(native(conflict.source).bytes, a.bytes);
}
for (const src of [
  "BANK\nCALL foo\ndone: JMP done\n.org $2100\nfoo: RET",
  ".reg ptr,A0\n.var buf[3]=$F0\nADD [ptr]\nST [buf+2]\nJMP 0",
  "BW1 join\nBANK\njoin: CALL13 7\nRET\n.org 7\nRET\n.org $2007\nRET",
  ".org $FF\nADDI 4",
  ".byte $33,$38,$40,$2B\n.hole 4\n.kind 2\nRET",
]) {
  const a = build(src, {}, { wrap: true });
  const rec = disassemble(a.bytes, a.kind, isa, a);
  const b = native(rec.source);
  assert.deepEqual(b.bytes, a.bytes);
  assert.deepEqual(b.kind, a.kind);
  if (src.includes("foo")) assert.match(rec.source, /CALL FOO/);
  if (src.includes("ptr")) assert.match(rec.source, /ST \[BUF \+ 2\]/);
  if (src.includes("join")) assert.match(rec.source, /CALL13 \$0007/);
}
console.log(
  "Scoped project expansion, diagnostics, formatting and symbolic recovery passed",
);
for (const match of readFileSync("docs/assembly.md", "utf8").matchAll(
  /```asm\n([\s\S]*?)```/g,
)) {
  const result = build(match[1], {
    "lib/crt.inc": readFileSync("examples/assembly/lib/crt.inc", "utf8"),
  });
  assert.deepEqual(result.issues, []);
}

// Different encodings of the same visible text. The ROM keyboard folds
// shared glyphs while the seven-bit display row preserves script.
const textExample =
  'greeting: .iskra "ПЕЧАТЬ"\n.bosgi "ПЕЧАТЬ"\n.iskra "A ; B, ""X""" ; keep';
const greeting = build(textExample);
assert.deepEqual(greeting.issues, []);
assert.deepEqual(greeting.bytes.slice(0, 22), [
  0xf0,
  0x45,
  0xfe,
  0x41,
  0x54,
  0xf8,
  0x70,
  0x65,
  0x7e,
  0x61,
  0x74,
  0x78,
  ...Buffer.from('A ; B, "X"'),
]);
assert.deepEqual(build(format(textExample)).bytes, greeting.bytes);
assert.deepEqual(
  build('.macro msg what\n.iskra what\n.endmacro\nmsg "СЧЕТ "').bytes.slice(
    0,
    5,
  ),
  [0x43, 0xfe, 0x45, 0x54, 32],
);
for (const bad of [
  '.iskra "Ё"',
  '.bosgi "abc"',
  '.iskra "abc',
  '.iskra "П" extra',
])
  yes("E1001", bad);
assert.deepEqual(
  build('.iskra7 "ВЫВОД"').bytes.slice(0, 5),
  [0x42, 0x79, 0x42, 0x4f, 0x64],
);
const russian = "ЪЮАБЦДЕФГХИЙКЛМНОПЯРСТУЖВЬЫЗШЭЩЧ";
assert.deepEqual(
  build('.bosgi "' + russian + '"').bytes.slice(0, 32),
  Array.from({ length: 32 }, (_, i) => 95 + i),
);
const folded = build('.iskra "' + russian + '"').bytes.slice(0, 32);
assert.deepEqual(
  build('.iskra7 "' + russian + '"').bytes.slice(0, 32),
  folded.map((b) => b & 127),
);
const packed = 'selector: .nibbles "09AF 12 3b"';
assert.deepEqual(build(format(packed)).bytes.slice(0, 4), [9, 175, 18, 59]);
for (const bad of ['"1"', '"1 2"', '""', '"1Z"', "1234"])
  yes("E1001", ".nibbles " + bad);
const scoped = `.scope
.reg cursor, A1
.equ stride, 11
ADD cursor
ADDI stride
.scope
.reg cursor, A2
ADD cursor
.endscope
ADD cursor
.endscope
.bcd "31 41 59"`;
assert.deepEqual(
  build(format(scoped)).bytes,
  build("ADD A1\nADDI 11\nADD A2\nADD A1\n.byte $31,$41,$59").bytes,
);
for (const bad of [
  ".scope",
  ".endscope",
  ".scope\n.reg a2, B1\n.endscope",
  '.bcd "0A"',
  '.bcd "123"',
  ".scope\n.equ x, 2\n.equ X, 3\n.endscope",
])
  yes("E1001", bad);
assert.ok(
  build(scoped + "\nADD cursor").issues.some((i) => i.code.startsWith("E")),
);
yes("E1001", ".scope\n".repeat(33));
yes("E1001", '.scope\n.include "child"\n.endscope', { child: ".endscope" });
const aliases = `.scope
.equ step, 2
.repeat step
  .scope
  .reg at, A2
  ADD at
  .endscope
.endrepeat
.iskra "STEP"
.endscope`;
assert.deepEqual(
  build(aliases).bytes,
  build('ADD A2\nADD A2\n.iskra "STEP"').bytes,
);

// A confirmed alternate entry must assemble to its owner's operand.
{
  const source = "BW2 $42\n.overlap $0001\nSUB B2\nRET";
  const a = build(source);
  assert.deepEqual(a.starts, { 0: 2, 1: 1, 2: 1 });
  assert.equal(a.lines[1], 3);
  const listing = disassemble(a.bytes, a.kind, isa, {
    ...a, retained: {}, roles: [1, 3, 1],
  });
  assert.equal(listing.decoded[1], "SUB B2");
  const b = build(listing.source);
  assert.deepEqual(b.bytes, a.bytes);
  assert.deepEqual(b.starts, a.starts);
  for (const bad of ["SUB B1", ".byte $42", "ADDI 0", "RET", ""])
    assert.match(build(source.replace("SUB B2", bad)).issues[0].code, /^E110[12]$/);
  for (const bad of [".byte $2E,$42", ".hole 2", "BW2 $42\nRET"])
    assert.equal(build(source.replace("BW2 $42", bad)).issues[0].code, "E1102");
}

// A shared opcode may own an immediate of its own. The owner must
// consume only the shared byte, leaving the following JMP at $0952.
{
  const src = ".org $094F\nJMP $0922\n.overlap $0950\nORI $57\nJMP $0922";
  const a = build(src);
  const roles = { 0x94f: 1, 0x950: 3, 0x951: 2, 0x952: 1, 0x953: 2 };
  assert.deepEqual(a.starts, { 0x94f: 2, 0x950: 2, 0x952: 2 });
  assert.equal(a.lines[0x950], a.lines[0x951]);
  const listing = disassemble(a.bytes, a.kind, isa, { ...a, retained: {}, roles });
  assert.equal(listing.decoded[0x950], "ORI $57");
  assert.equal(listing.decoded[0x951], undefined);
  const b = build(listing.source);
  assert.deepEqual(b.bytes, a.bytes);
  assert.deepEqual(b.starts, a.starts);
  assert.equal(build(src.replace("ORI", "XORI")).issues[0].code, "E1102");
  assert.equal(build(src.replace("094F", "09FE").replace("0950", "09FF")).issues[0].code, "E1101");
}

// In the bounded $C0 recording, both bytes of the CALL also belong to
// instructions on the primary path. Neither neighbor can be dropped.
{
  const src = ".org $38B3\nJMP $3809\n.overlap $38B4\nCALL13 $0924\nADD [$38]\nRET";
  const a = build(src);
  assert.deepEqual(a.starts, { 0x38b3: 2, 0x38b4: 2, 0x38b5: 2, 0x38b7: 1 });
  assert.equal(a.lines[0x38b4], 4);
  assert.equal(a.lines[0x38b5], 5);
  const roles = { 0x38b3: 1, 0x38b4: 2, 0x38b5: 1, 0x38b6: 2, 0x38b7: 1 };
  const listing = disassemble(a.bytes, a.kind, isa, {
    ...a, retained: {}, roles, bounded: { 0x38b4: 2 }, edges: { 0x38b4: [0x2924] },
  });
  assert.equal(listing.decoded[0x38b4], "CALL13 $0924");
  assert.equal(listing.decoded[0x38b5], "ADD [$38]");
  assert.ok(listing.references.some(r => r.pc === 0x38b4 && r.target === 0x2924));
  const b = build(listing.source);
  assert.deepEqual(b.bytes, a.bytes);
  assert.deepEqual(b.starts, a.starts);
  assert.equal(build(src.replace("0924", "0824")).issues[0].code, "E1102");
  assert.equal(build(src.replace("0924", "0925")).issues[0].code, "E1103");
  assert.equal(build(src.replace("ADD [$38]", ".byte $24")).issues[0].code, "E1103");
  assert.equal(build(src.replace("38B3", "38FE").replace("38B4", "38FF")).issues[0].code, "E1101");
}

// A completed table read cannot justify introducing a store on its own.
{
  const a = build("ST B9\nRET");
  const opts = { ...a, retained: {}, roles: [4, 1] };
  for (const bounded of [{}, { 0: 2 }])
    assert.equal(disassemble(a.bytes, a.kind, isa, { ...opts, bounded }).decoded[0], undefined);
  const listing = disassemble(a.bytes, a.kind, isa, { ...opts, bounded: { 0: 1 } });
  assert.equal(listing.decoded[0], "ST B9");
  assert.match(listing.source, /bounded \+ table/);
  assert.deepEqual(build(listing.source).starts, a.starts);
}

// A full audit can execute records which the smaller keyboard catalog
// only reads. Keep both roles without fabricating a catalog retirement.
{
  const a = build("ADD.L A1\nCALL13 $00B0\nCALL13 $0000");
  const opts = { ...a, retained: {}, roles: [4, 4, 4, 4, 4] };
  const partial = disassemble(a.bytes, a.kind, isa, { ...opts, audited: { 0: 2, 1: 1 } });
  assert.deepEqual(partial.decoded, {});
  const listing = disassemble(a.bytes, a.kind, isa, { ...opts, audited: { 0: 1, 1: 2, 3: 2 } });
  assert.equal(listing.source.match(/audit \+ table/g)?.length, 3);
  assert.doesNotMatch(listing.source, /executed|bounded/);
  assert.deepEqual(build(listing.source).starts, a.starts);
  assert.deepEqual(build(listing.source).bytes, a.bytes);
}
