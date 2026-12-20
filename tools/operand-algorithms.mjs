// Executed columns of the trainer's priority and dimension tables.
// Only the justified inputs are claimed for the accidental CALLs.
const classes = [
  0xa3, 0xb6, 0xc9, 0xe3, 0x95, 0x30, 0x3a, 0, 0x35, 0x51, 0xc8, 0x5b, 0x5b,
  0xc9, 0x6c, 0x5b,
];
const secondPriority = new Map([
  [0xfa, 0x3b],
  [0xfc, 0xc3],
]);

export function checkOperandTables(rom) {
  for (let n = 1; n <= 9; ++n) {
    const value = (rom[0x2308 + n] << 8) | rom[0x22ff + n];
    if (value !== n * 100) throw Error("Changed DIMENSION column " + n);
  }
  if (classes.some((b, i) => rom[0x399f + i] !== b))
    throw Error("Changed stacked operator class");
  for (const [index, value] of secondPriority)
    if (rom[0x3900 + index] !== value)
      throw Error("Changed alternate operator priority");
}

export const operandAlgorithms = {
  0x399c:
    "class ← A5 >> 4\njump to $3900 + ROM[$399F + class]\nclasses 8, 9, 11 and 15 use another dispatch's offsets on a different page",
  0x3951:
    "operator ← byte(0 − A2.low), without popping\nA5 ← operator\ncompare ROM[$3900 + operator] with RAM[$43]\n$FA and $FC both win and dispatch as class fifteen",
  0x3935:
    "class eight enters the priorities 3 and 4 as CALL $2304\nbank one supplies the high address bit\npush $3937 and enter the low hundreds row with ACC zero",
  0x2304:
    "A4 ← $FF by decrementing zero\nx ← RAM[$00FF] XOR $84\nlow ← byte(pointer_2.low + x)\nincrement low, carrying only this second addition into the page\ncall $2101 to emit an empty name",
  0x2101:
    "save page B4 and offset RAM[$85]\nread backwards from pointer six, then advance past the delimiter\nif already back at six, print all 65536 source bytes before equality\nrestore fifteen and return to $230D, which repeats from $2102",
  0x2311:
    "the high byte of 900 and ADD B2 encode CALL $2382\nadd three to ACC and write that result to the last register read, A0\nsubtract one from cleared ACC, skip the poll and fetch via pointer one",
};

export function checkOperand(steps, i, ram, check) {
  const at = (n) => steps[i + n],
    to = (n, pc) => at(n)[1] === pc,
    saved = (n, addr, val) =>
      at(n).at(-4) === addr && at(n).at(-1) === val && at(n).at(-5) === 1;
  const row = at(0),
    pc = row[0],
    acc = row[3] & 255;
  check(row[3] >> 10 === 1);
  if (pc === 0x399c) {
    const high = ram[29] >> 4;
    check(
      !acc &&
        at(1)[7] === 0x399f + high &&
        to(1, 0x3900 + classes[high]) &&
        !(at(1)[4] & 255),
    );
  } else if (pc === 0x3951) {
    const op = -(ram[26] & 15) & 255;
    const priority = secondPriority.get(op);
    check(!acc && saved(1, 29, op) && saved(3, 30, ram[67]));
    check(
      at(5)[7] === 0x3900 + op &&
        at(5)[8] === priority &&
        priority >= ram[67] &&
        to(7, 0x399c),
    );
    check(at(9)[7] === 0x39ae && to(9, 0x395b) && row[5] === at(9)[6]);
  } else if (pc === 0x3935) {
    check(
      !acc && to(0, 0x2304) && row[2] === 1 && row[6] === ((row[5] + 1) & 15),
    );
  } else if (pc === 0x2304) {
    const bias = ram[255] ^ 132,
      low = (ram[107] + bias) & 255;
    check(
      !acc &&
        saved(0, 28, 0) &&
        saved(1, 28, 255) &&
        to(4, 0x2000) &&
        (at(4)[3] & 255) === bias,
    );
    check(
      saved(6, 107, (low + 1) & 255) && to(7, low === 255 ? 0x2006 : 0x2005),
    );
    check(low !== 255 && to(9, 0x2101));
  } else if (pc === 0x2101) {
    check(!acc && saved(1, 27, ram[36]) && saved(3, 28, ram[133]));
    check(ram[114] === 0 && ram[115] === 168 && ram[167] === 0);
  } else if (pc === 0x2311) {
    check(steps[i - 2][0] === 0x220c && acc === ((ram[108] - ram[24]) & 255));
    check(to(0, 0x2382) && saved(1, 24, (acc + 3) & 255) && to(3, 0x2388));
    check(
      ram[104] === 0 &&
        ram[105] === 0x87 &&
        at(12)[7] === 0x1687 &&
        at(12)[8] === 0,
    );
  }
}

// At $163F the ordinary parser has encountered an option and turned on
// the skip path. Predict the *heads* from ROM. Reading an opcode here
// must not be interpreted as executing it or as parsing an actual call.
export function checkBootScan(steps, rom, check) {
  let cursor = 0x1640,
    scanning = false;
  for (const row of steps) {
    if (row[0] !== 0x16c6) continue;
    if (!scanning) {
      if (row[7] === 0x163f) scanning = true;
      continue;
    }
    check(row[7] === cursor && row[8] === rom[cursor]);
    if (cursor === 0x1680) return;
    const head = rom[cursor];
    if (head < 32 || head === 0x80) cursor += 2;
    else if (head < 0x80 || head >= 0xc0 || head === 0xa3) cursor++;
    else throw Error("Review option inside startup code");
  }
  throw Error("Startup scan failed to rejoin the grammar");
}
