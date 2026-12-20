// The two selector directories have the same contents. The return
// discipline differs, as do the page base and the precision of the operands.
export const scientificPairs = [
  [0x3a6b, 0x005f, "Start a scientific function",
    "П7 subtracts the low digit of A3. The trainer receives the index directly. B5 and A4 come from matching columns at П7 $3A00 and $3B00 or П10 $0018 and $0028. Only П7 has recorded degree conversions at indices 12 and 13."],
  [0x3b2a, 0x0074, "Choose the small-argument path",
    "The second addition tests a signed seven-bit scale. With exponent −2, −3 or below, test for SH or TH. The zero header also passes. At −1 the second addition carries, bypassing both tests."],
  [0x3b37, 0x0081, "Replace both selector bytes",
    "SH enters with ACC zero, TH with one. Both start with the low digit of $CA. Later the saved choice selects $D1 or $D2 through $3EB8 or $041B."],
  [0x39f0, 0x01f3, "Read half a selector byte",
    "B5 is relative to $3900 on П7 and $0103 on П10. Only the low half advances B5. The trainer dispatches to $0930 after the read. П7 keeps the half selection on the same page."],
  [0x3b52, 0x0094, "Decode a scientific operation",
    "Digits 0…6 go directly to the second dispatch stage. Digits 7…15 wrap after adding nine and index a table of nine actions. П7 restores page zero explicitly."],
  [0x3eb7, 0x0279, "Resume a selector stream",
    "Both add the full A4 to the incoming bias. The trainer calls $041B to reach page four. П7 reads the corresponding table on the same page. Both clear only the phase digit before continuing."],
  [0x3ab1, 0x07eb, "Give the result back to the evaluator",
    "For HIP SIN, П7 calls into bank zero with $C0 and dispatches back to the expression scan. The trainer writes B0 itself and returns twice via $0860 to П9 $3A4F."],
];

const scale =
  "e ← signed_seven_bits(B2 & $7F)\nif e ≥ −1 keep the directory pair\nelse if function = 3 or 5 replace it\nelse keep it\nThe zero header $40 behaves like −64 here.";
const replace =
  "A4 ← $19 + ACC   (SH gives $19, TH $1A)\nACC ← 0 after the store\nB5 ← $CA\ncontinue with the low half first";
const dispatch = (other, base) =>
  "digit ← next selector half\nA5.low ← digit\nA2.low ← (9 + digit) mod 16\nif digit < 7 set mode zero at " + other +
  "\nelse A5.low ← A2.low and dispatch through " + base + " + A2.low";

export const standardScience = {
  0x3a6b:
    "function ← low(ACC + A5.low − A3.low)\nA5.low ← function, A3.low ← 0\nB5 ← ROM[$3A00 + function]\ncall $3B1E for the control byte",
  0x3b1e:
    "A4 ← ROM[$3B00 + A5.low]\nB1 ← byte(B1 − 1)\n" + scale,
  0x3b37: replace,
  0x39f0:
    "A2 ← ROM[$3900 + byte(ACC + B5)]\nA4 ← A4 XOR $10\nif A4.high ≠ 0 return A2.high\nelse advance B5 modulo 256 and return A2.low",
  0x3b52: dispatch("$3B6B", "$3B61"),
  0x3eb7:
    "B5 ← ROM[$3E00 + byte(ACC + A4)]\nA4.high ← 0\nresume at $3E5B with the new offset",
};
export const trainerScience = {
  0x005f:
    "function ← low(ACC)\nA5.low ← function, A3.low ← 0\nB5 ← ROM[$0018 + function], A4 ← ROM[$0028 + function]\nB1 ← byte(B1 − 1)\n" + scale,
  0x0081: replace,
  0x0087:
    "A6 ← 0, A7 ← 0\nRAM[$35] ← (B2 & $80) + A5.low\nRAM[$37] ← 0, B7 ← $98\nread the first operation at $0094",
  0x0094: dispatch("$020A", "$00A2"),
  0x0279:
    "B5 ← ROM[$0400 + byte(ACC + A4)] via $041B\nA4.high ← 0\nresume at $02DD with the new offset",
};

// Work from the signed exponent independently of the two machine additions.
// $40 (the zero header) follows the same path as an exponent of −64.
export function smallArgument(header) {
  const code = header & 127;
  return (code < 64 ? code : code - 128) < -1;
}

export function checkDirectories(image, rom, audit) {
  const p7 = image === "p7";
  function column(pc, reader, hex, required) {
    for (let i = 0; i < hex.length / 2; ++i) {
      const expected = parseInt(hex.slice(2 * i, 2 * i + 2), 16);
      if (rom[pc + i] !== expected ||
          (required(i) && !audit.readers[pc + i]?.includes(reader)))
        throw Error("Scientific directory at $" + (pc + i).toString(16));
    }
  }
  const ordinary = (i) => i <= 11 || i === 14 || (p7 && i < 14);
  column(p7 ? 0x3a00 : 0x18, p7 ? 0x3a70 : 0x64,
    "585e68a5a5a500a526232790121c7e00", ordinary);
  column(p7 ? 0x3b00 : 0x28, p7 ? 0x3b1f : 0x69,
    "07170710111313120c1c080000100013", ordinary);
  column(p7 ? 0x3e00 : 0x400, p7 ? 0x3eb8 : 0x41b,
    "c6c77dc10b0b0b10494a4c4d4f504f50939393c0be93bf7d7bd1d2",
    (i) => i !== 0x15);
}

export function checkScience(p7, steps, i, ram, check, rom) {
  const at = (n) => steps[i + n],
    pc = at(0)[0],
    acc = at(0)[3] & 255,
    store = (n, where, value) =>
      at(n).at(-5) === 1 && at(n).at(-4) === where && at(n).at(-1) === value,
    slot = (n, where) => at(n)[7] === where && at(n)[8] === rom[where];
  const functionDigit = ram[29] & 15;
  if (pc === 0x3a6b) {
    const index = (acc + functionDigit - (ram[27] & 15)) & 15;
    check(store(2, 29, (ram[29] & 240) | index) && store(3, 27, ram[27] & 240));
    check(slot(5, 0x3a00 + index) && store(6, 37, rom[0x3a00 + index]));
    check(at(7)[1] === 0x3b1e);
  } else if (pc === 0x005f || pc === 0x3b1e) {
    const index = p7 ? functionDigit : acc & 15;
    if (p7) check(acc === 0);
    else {
      check(store(0, 29, (ram[29] & 240) | index) && store(1, 27, ram[27] & 240));
      check(slot(4, 0x18 + index) && store(5, 37, rom[0x18 + index]));
    }
    const base = (p7 ? 0x3b00 : 0x28) + index;
    const k = p7 ? 1 : 8;
    check(slot(k, base) && store(k + 1, 28, rom[base]));
    check(store(k + 3, 33, (ram[33] - 1) & 255));
    const small = smallArgument(ram[34]),
      resume = p7 ? 0x3b3d : 0x87,
      change = p7 ? 0x3b37 : 0x81;
    check(at(k + 8)[1] === (small ? (p7 ? 0x3b2c : 0x76) : resume));
    if (!small) return;
    check(at(k + 11)[1] === (index === 3 ? change : p7 ? 0x3b31 : 0x7b));
    if (index !== 3)
      check(at(k + 14)[1] === (index === 5 ? change - 1 : resume));
  } else if (pc === 0x3b37 || pc === 0x81) {
    check(smallArgument(ram[34]) && (functionDigit === 3 || functionDigit === 5));
    check(acc === Number(functionDigit === 5) &&
      store(1, 28, functionDigit === 5 ? 0x1a : 0x19) && store(3, 37, 0xca));
  } else if (pc === 0x87) {
    check(!acc && store(0, 30, 0) && store(1, 31, 0));
    check(store(5, 53, (ram[34] & 128) | functionDigit) &&
      store(6, 55, 0) && store(8, 39, 0x98));
  } else if (pc === 0x39f0) {
    const base = 0x3900 + ((acc + ram[37]) & 255);
    const high = ram[28] >> 4 !== 1;
    check(slot(1, base) && store(2, 26, rom[base]) && store(5, 28, ram[28] ^ 16));
    if (!high) check(store(8, 37, (ram[37] + 1) & 255));
    check((at(high ? 7 : 9)[4] & 255) === (high ? rom[base] >> 4 : rom[base] & 15));
  } else if (pc === 0x3b52 || pc === 0x94) {
    const base = (p7 ? 0x3900 : 0x100) + ((acc + ram[37] + (p7 ? 0 : 3)) & 255);
    const high = ram[28] >> 4 !== 1;
    const digit = high ? rom[base] >> 4 : rom[base] & 15;
    const k = (p7 ? 10 : 12) + (high ? 0 : 2);
    check(store(k, 29, (ram[29] & 240) | digit));
    const n = k + (p7 ? 5 : 4);
    check(store(n - 1, 26, (rom[base] & 240) | ((digit + 9) & 15)));
    if (digit < 7) check(at(n)[1] === (p7 ? 0x3b6b : 0xf2));
    else check(slot(n + 4, (p7 ? 0x3b61 : 0xa2) + digit - 7));
  } else if (pc === 0x3eb7 || pc === 0x279) {
    const base = (p7 ? 0x3e00 : 0x400) + ((acc + ram[28]) & 255);
    const k = p7 ? 2 : 4;
    check(slot(p7 ? 1 : 2, base) && store(k, 37, rom[base]) &&
      store(k + 1, 28, ram[28] & 15));
  }
}

// Compare ordered (relative byte, half, digit) triples. A set of addresses
// would miss a repeated read, a phase change or a substituted selector.
export function compareScientificStreams() {
  const streams = new Map();
  function record(image, name, steps) {
    if (!/^(math|hyper)-/.test(name)) return;
    const p7 = image === "p7";
    const stream = [];
    let slot;
    for (const row of steps) {
      if (row[0] === (p7 ? 0x39f1 : 0x1f5)) {
        if (slot !== undefined) throw Error(name + " skipped a selector");
        slot = row[7] - (p7 ? 0x3900 : 0x103);
      }
      const low = row[0] === (p7 ? 0x39fb : 0x938);
      if (low || row[0] === (p7 ? 0x39fd : 0x93a)) {
        if (slot === undefined) throw Error(name + " missing a selector pair");
        stream.push([slot, Number(low), row[4] & 255]);
        slot = undefined;
      }
    }
    if (slot !== undefined || !stream.length) throw Error(name + " incomplete stream");
    streams.set(image + "/" + name, JSON.stringify(stream));
  }
  function verify() {
    for (const [key, value] of streams) {
      if (!key.startsWith("trainer/")) continue;
      const name = key.slice(8).replace(/-f$/, "");
      if (streams.get("p7/" + name) !== value)
        throw Error(key + " and П7 selected different operations");
    }
  }
  return { record, verify };
}
