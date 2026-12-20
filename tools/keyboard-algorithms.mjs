// S1..S107 on the 007-30 matrix. Bit seven selects the register.
// П7 keeps one copy of the keypad, control keys and S107. The trainer
// uses the raw contact for the offset in both keyboard registers.
const keypad = "0123456789.-+/* ";
const commands = [
  4,
  2,
  1,
  10,
  8,
  16,
  9,
  17, // S35 through S42
  5,
  6,
  3,
  7,
  14,
  12,
  33,
  13,
  15,
  11, // S76 through S85
];
const index = (code) => {
  const pos = code & 127;
  if (pos === 106) return 91;
  if (pos >= 91) return null;
  if (pos >= 16 && pos < 75 && code >= 128) return pos + 76;
  return pos;
};

export function checkKeyboardTables(image, rom, audit) {
  function check(ok, at) {
    if (!ok) throw Error("Unexpected key translation at $" + at.toString(16));
  }
  const p7 = image === "p7";
  const table = p7 ? 0x200 : 0xe00,
    reader = p7 ? 0x2df : 0xe6c;
  const expected = new Set();
  for (const shift of [0, 128]) {
    for (let pos = 0; pos <= 106; pos++) {
      const code = shift + pos,
        slot = p7 ? index(code) : code;
      if (slot === null) continue;
      const addr = table + slot,
        result = rom[addr];
      expected.add(addr);
      if (pos < 16) check(result === keypad.charCodeAt(pos), addr);
      if (p7) continue;
      const control =
        pos >= 34 && pos <= 41
          ? commands[pos - 34]
          : pos >= 75 && pos <= 84
            ? commands[pos - 75 + 8]
            : null;
      if (control !== null) check(result === control, addr);
      else check(result >= 32, addr);
    }
  }
  const reads = Object.keys(audit.readers)
    .map(Number)
    .filter((slot) => audit.readers[slot].includes(reader));
  check(
    reads.length === expected.size && reads.every((slot) => expected.has(slot)),
    reader,
  );
  if (!p7) {
    check(rom[0xe6b] === 18 && rom[0xeeb] === 18, 0xe6b);
    // Each of the 17 commands has two physical register values. ENTER
    // is a printable end-of-line token and is excluded from this set.
    const distinct = new Set(
      [...expected].map((a) => rom[a]).filter((x) => x < 32),
    );
    check(
      distinct.size === 17 && !distinct.has(0) && Math.max(...distinct) === 17,
      reader,
    );
  }
}

// Compare full machine steps. A changed input can survive in the old
// value of B1 at a later store. No write outside B1/BF may differ.
const rawFields = new Map([
  [0xc06, [8]],
  [0xc07, [4]],
  [0xc08, [3, 11]],
  [0xc10, [4, 10, 11]],
  [0xc11, [3, 4]],
  [0xf27, [3, 11]],
  [0xf49, [4, 10, 11]],
  [0xf4a, [3, 4]],
  [0xe6c, [3, 7]],
  [0xf4c, [10]],
  [0xc46, [10]],
]);

export function compareContacts(primary, alternate, substitutions) {
  const { steps, keys } = primary;
  if (
    alternate.keys.length !== keys.length ||
    alternate.steps.length !== steps.length
  )
    throw Error("Keyboard substitution changed the length of the recording");
  function expect(a, b, n) {
    const key = (a & 255).toString(16).padStart(2, "0");
    const mapped =
      substitutions[key] === undefined
        ? a
        : (a & ~255) | parseInt(substitutions[key], 16);
    if (b !== mapped)
      throw Error("Wrong register substitution at step " + (n + 1));
  }
  for (const [j, [boundary, code]] of keys.entries()) {
    if (boundary !== alternate.keys[j][0]) throw Error("Key boundary moved");
    expect(code, alternate.keys[j][1], boundary);
  }
  for (let i = 0; i < steps.length; i++) {
    const a = steps[i],
      b = alternate.steps[i];
    if (a.length !== b.length)
      throw Error("Different event lengths at " + (i + 1));
    for (let k = 0; k < a.length; k++) {
      if (a[k] === b[k]) continue;
      if (!rawFields.get(a[0])?.includes(k))
        throw Error("Key substitution leaked at " + (i + 1));
      expect(a[k], b[k], i);
    }
  }
}

export const standardKeys = {
  0x44b:
    "code ← A5, set B5 to one\npos ← code AND $7F\nif pos = $6A use index $5B\nelse if pos ≥ $5B use the operator route at $04B7\nelse if shifted and $10 ≤ pos ≤ $4A use pos + $4C\nelse use pos\nstore the index in B4 and translate at $02DF",
  0x2df:
    "slot ← $0200 + ACC\nA5 ← ROM[slot]\nreturn with ACC zero\nkeypad and commands share positions between registers",
  0x4b7:
    "if bit seven of A5 is set use byte(A5 + $35)\nelse use byte(A5 + $A6)\nBANK selects $36EA to write the result to $10\nS92..S106 supply 1..15 or 16..30, bypassing $02DF",
};

export const trainerKeys = {
  0x251f:
    "index ← RAM[$47]\nread $2523 + index on page $25\n0  enter the ? test\n1  count FORMAT items\n2  append a decimal digit",
  0x2526:
    "call П10 to emit CR and LF after the question mark\nrepeat at $2529, independently of the grammar cursor",
  0x2529:
    "POLL sets W2 from the keyboard request\nif clear jump back to POLL\nif set select П10 and call read_keyboard\nDISPLAY and RUN also supply raw bytes",
  0x252e:
    "BA ← byte returned by device one\nRAM[$41] ← 0\nprint three octal digits and a space via П10\nrepeat at $2529 without translating the contact",
  0xd4b:
    "x ← ((RAM[$41] & 1) << 8) | BA\nfor shift in 6, 3, 0\n  emit $30 + ((x >> shift) & 7)\n$0DAA has already printed a fourth digit at the left\n$2535 starts here with bit eight clear",
  0x2df2:
    "after closing a direct ВЫВОД list\n  ACC ← $24\n  jump to the shared append at $2D1A\n  store the dollar sign at pointer nine\n  continue through $2D1C",
  0xf49:
    "contact ← BF\nCALL read_keyboard_map with the high bit intact\nBF ← translated byte\nif $1F − BF has no full borrow route a command at $0F65\nelse dispatch on interpreter_state, preserving BF for text input",
  0xf65:
    "if translated_key ≤ $0B\n  dispatch on that byte through $0F70\nelse\n  subtract twelve modulo 256 at $100A\n  dispatch through $100E\nword entry uses $21, outside both command tables",
  0x249d:
    "pointer_11 ← pointer_9 (translated position)\npointer_10 ← pointer_2 (input position)\nworkspace_switch ← 1\nresume at dispatch_workspace_action\n$7B:$7C is the low byte of ten and high byte of eleven",
  0x35cc:
    "if BA.low = 0 continue to save_reference_context\nelse compute low(selector_count − control_flags)\nsubtract one, setting W1 if the difference was nonzero\nif W1 enter $3553 with ACC zero and report octal 0062\nelse continue at $35D0",
};

export function checkKeys(p7, steps, i, ram, check) {
  const at = (n) => steps[i + n],
    pc = at(0)[0],
    acc = at(0)[3] & 255;
  const before = (n) => at(n)[3] & 255;
  const after = (n) => at(n)[4] & 255;
  const dest = (n) => at(n)[1];
  function write(n, addr, byte) {
    const row = at(n);
    return row.at(-5) === 1 && row.at(-4) === addr && row.at(-1) === byte;
  }
  function find(site, start, limit) {
    for (let n = start; n <= start + limit && i + n < steps.length; n++)
      if (at(n)[0] === site) return n;
    throw Error("Missing key or selector action after step " + (i + 1));
  }
  if (p7) {
    const raw = ram[29];
    if (pc === 0x2df) {
      check(
        acc < 151 &&
          at(0)[7] === 0x200 + acc &&
          write(1, 29, after(0)) &&
          after(2) === 0,
      );
    } else if (pc === 0x44b) {
      const offset = index(raw);
      check(!acc && write(1, 37, 1) && write(4, 24, raw & 127));
      if (offset === null) check(dest(13) === 0x4b7);
      else {
        const save = find(0x472, 8, 19);
        check(
          write(save, 36, offset) &&
            before(save + 3) === offset &&
            at(save + 3)[7] === 0x200 + offset,
        );
      }
    } else {
      const k = find(0x36eb, 4, 8);
      const n = (raw + (raw & 128 ? 0x35 : 0xa6)) & 255;
      check(!acc && n >= 1 && n <= 30 && write(k, 16, n));
    }
    return;
  }
  if (pc === 0x251f) {
    const n = ram[0x47];
    check(!acc && n < 3 && at(1)[7] === 0x2523 + n &&
      dest(1) === [0x2526, 0x253c, 0x2549][n]);
  } else if (pc === 0x2526) {
    check(!acc && dest(1) === 0xca5);
    check(at(find(0x2529, 2, 1024) - 1)[0] === 0xcad);
  } else if (pc === 0x2529) {
    const ready = (at(0)[4] & 512) !== 0;
    check(!acc && dest(1) === (ready ? 0x252e : 0x252c));
    if (!ready) check(dest(2) === pc);
  } else if (pc === 0x252e) {
    // The byte is an external input. Predict all uses from the first IN.
    const read = find(0xc07, 2, 12);
    const contact = after(read);
    const save = find(0x2531, read, 16);
    check(!acc && dest(1) === 0xc00 && write(read + 1, 33, contact));
    check(write(save, 42, contact) && write(save + 1, 0x41, 0));
    check(dest(save + 3) === 0xd4b);
    const space = find(0x2538, save + 4, 1024);
    check(dest(space) === 0x12bb && dest(find(0x253a, space, 512)) === 0x2529);
  } else if (pc === 0xd4b) {
    const x = ((ram[0x41] & 1) << 8) | ram[42];
    let j = 0;
    check(!acc);
    for (const [site, shift] of [[0xd5e, 6], [0xd6a, 3], [0xd71, 0]]) {
      j = find(site, j, 1024);
      check(before(j) === 0x30 + ((x >> shift) & 7) && dest(j) === 0xc59);
    }
  } else if (pc === 0x2df2) {
    const cursor = (ram[0x78] << 8) | ram[0x79];
    check(!acc && dest(1) === 0x2d1a && before(2) === 0x24);
    check(write(find(0x223f, 3, 24), cursor, 0x24));
  } else if (pc === 0xf49) {
    const code = ram[47];
    check(
      !acc &&
        (code & 127) < 107 &&
        before(1) === code &&
        at(2)[7] === 0xe00 + code,
    );
    const value = after(2);
    check(
      write(4, 47, value) &&
        dest(7) === (value < 32 ? 0xf65 : 0xf52) &&
        !!(at(7)[3] & 512) === value < 32,
    );
  } else if (pc === 0xf65) {
    const value = ram[47];
    check(
      !acc &&
        value >= 1 &&
        value <= 17 &&
        dest(2) === (value <= 11 ? 0xf6d : 0xf6a),
    );
    const k = value <= 11 ? 4 : 6;
    check(
      at(k)[2] === 3 &&
        at(k)[7] === (value <= 11 ? 0xf70 + value : 0x100e + value - 12),
    );
  } else if (pc === 0x249d) {
    const first = find(0x20a5, 2, 28),
      second = find(0x20a5, first + 1, 36);
    check(
      !acc && write(first, 124, ram[120]) && write(first + 6, 125, ram[121]),
    );
    check(
      write(second, 122, ram[106]) &&
        write(second + 6, 123, ram[107]) &&
        write(find(0x24a6, second, 16), 100, 1),
    );
  } else if (pc === 0x35cc) {
    const tested = (ram[42] & 15) !== 0;
    const mismatch = tested && ((ram[78] - ram[68]) & 15) !== 0;
    const k = find(0x35ce, 1, 16);
    check(
      !acc &&
        !!(at(k)[3] & 256) === mismatch &&
        dest(k) === (mismatch ? 0x3553 : 0x35d0) &&
        after(k) === 0,
    );
    if (mismatch) check(after(k + 1) === 0x32);
  }
}
