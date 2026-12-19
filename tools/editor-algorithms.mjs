// The tables are written independently of the decoder. Check the static
// selector bounds as well as the slots that the keyboard sessions read.
const lengths = [
  2, 2, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 1, 1, 3, 4, 2, 1, 2, 1, 2, 3, 3, 2, 2, 3,
  1, 5, 5, 1, 1, 1,
];
const characters = "()*/.EFXHI[[((((";
const classes = [
  0xf6, 0xf6, 0xc7, 0xc7, 0xc7, 0xc7, 0xc7, 0xc7, 0xfb, 0xc4, 0xd1, 0xd1, 0xe7,
  0xc7, 0xc7, 0xc7,
];

export function checkEditorTables(rom) {
  function requireBytes(pc, expected) {
    for (const [i, byte] of expected.entries()) {
      if (rom[pc + i] !== byte)
        throw Error("Unexpected listing byte at $" + (pc + i).toString(16));
    }
  }
  // The mask and offset instructions delimit the arrays even for codes
  // with no retained example. Guard their use as well as the literal data.
  requireBytes(0x27af, [0x8f, 0xf0, 0xa0, 0x30, 0x27]); // BF.high dispatch
  requireBytes(0x27e7, [0x8f, 0x23, 0x50, 0x08, 0x30]); // upper lengths
  requireBytes(0x28ce, [0x8f, 0x21, 0x0f, 0x08, 0x30]); // lower lengths
  requireBytes(0x2830, [0x23, 0x34, 0x26, 0x3b]);
  requireBytes(0x297d, [0x21, 0x0f, 0x23, 0x83, 0x26, 0x3b]);
  requireBytes(0x27b4, classes);
  requireBytes(0x2834, lengths);
  requireBytes(
    0x2983,
    Array.from(characters, (c) => c.charCodeAt(0)),
  );
  for (let code = 0; code < 256; code++) {
    const group = code >> 4;
    const nibble = code & 15;
    if (group !== 8 && group !== 12) continue;
    const index = group === 8 ? nibble : (code + 0x50) & 255;
    if (index !== nibble + (group === 8 ? 0 : 16))
      throw Error("Editor index for $" + code.toString(16));
    requireBytes(0x2834 + index, [lengths[index]]);
  }
}

export const editorAlgorithms = {
  0xd1d:
    "entered after a wrap before a token\nif console_mode = 2 clear it\nexpand the token from the new column at $0D00",
  0xd27:
    "send SOH to device 5\nrepeat output_row times send LF\nrepeat output_column times send TAB\nreturn with B5 = ACC = 0 and W2 set",
  0xfdc:
    "if interpreter_state ≠ 1 continue at $0FEB\npointer_15 ← pointer_17\nBANK, call П9 to copy pointer_15 to pointer_2\nclear pointer_flag\nreport $0C (0014 RECALL) and resume polling",
  0x1020:
    "if low(interpreter_state) ≥ 2 report 0026\nif pointer_15 = pointer_17 report 0024\nelse decrement pointer_15, fetch BF\n$21 goes to undo_source_newline\notherwise borrow a row when column = 0",
  0x1053:
    "if BF + $30 carries, width ← ROM[$0B00 + byte(BF + $B5)]\nelse width ← 1\ncolumn ← byte(column − width)\nmove CRT there, blank width cells, return to that position\n$DD (:=) reads 2 at $0B92",
  0x1072:
    "output_column ← saved_column\noutput_row ← byte(output_row − 1)\nmove the cursor without sending spaces",
  0x10cb:
    "dispatch on interpreter_state\n0, 1  reject low(pointer_flag) ≠ 0 or pointer_2 = pointer_14\n2  resume input\n3  report 0031",
  0x20d5:
    "B0 ← ACC\nW2 ← byte in $30…39, $41…5A or $60…7E\nreturn with original byte in B0\ncall $20CA again to test for a digit alone",
  0x22f2:
    "if interpreter_state ≠ 1 call initialize_workspace_scan\nset interpreter_state to one\ndispatch to П10 to reset the input pointers",
  0x25a5:
    "if low(console_mode) = 0 dispatch through $25AA\nelse read listing_code through pointer_2\nmeasure its width starting at $25AF",
  0x2659:
    "advance pointer_2\nif low(console_mode) ≠ 0 and pointer_2 = pointer_14 clear console_mode\nresume at $2668",
  0x26bb:
    "while pointer_9 ≠ $00A8\n  decrement pointers two and nine with borrow\n  RAM[pointer_2] ← RAM[pointer_9]\nreturn with W1 set and ACC zero",
  0x270d:
    "record ← word(pointer_2 − saved_stack)\nappend record at pointer_3\nscan left from pointer_9 − 1 while letters or digits\n  remember if a letter has appeared\n  move start to each letter and to digits before seeing any letter\nappend start to complete the four-byte row",
  0x2747:
    "if low(saw_name_letter) = 0 set pointer_11 to pointer_10\ndecrement pointer_10 in either case\ncontinue scanning the spelling to the left",
  0x27b2:
    "dispatch on listing_code.high\n0,1  read a two-byte reference\n8  index or skip a record\n9  emit comma\nA,B  clear bit seven and suppress double quotes\nC  restore one character using two tables\nother  copy a single byte",
  0x27e7:
    "index ← byte(listing_code + $50)\nlength ← ROM[$2834 + index]\npointer_2 ← word(pointer_2 + length)\nlisting_code ← ROM[$2983 + low(listing_code)]\nemit it once at pointer_9 and advance the output",
  0x2830:
    "ACC 0…15 selects lengths for $80…8F\nACC 16…31 selects lengths for $C0…CF\nreturn ROM[$2834 + ACC], including the code byte",
  0x2865:
    "pointer_10 ← $0E00\nwhile pointer_10 ≠ pointer_3\n  pointer_8 ← read pair, advance pointer_10 twice\n  if pointer_8 = pointer_7 use the next pair as the spelling address\n  otherwise advance by two again\non a miss remember the current reference at $2881",
  0x2889:
    "pointer_4 ← spelling address from the second pair\nclear copied_character and numeric_label\nwhile letter or digit\n  if initial digit set numeric_label\n  if letter and numeric_label stop\n  append character, increment pointer_4\nconsume two bytes of input",
  0x28b2:
    "if no character copied yet set numeric_label\nkeep the previous classification otherwise\ncopy the digit at $28A2",
  0x28ba:
    "if A0 in $81…89 or A0 = $8F remember the record and spelling\nuse BF.low to look up the record length\nadvance pointer_2 by that length",
  0x297d:
    "index ← low(ACC)\nreturn ROM[$2983 + index]\n$CA and $CB both give [ even though their records differ in length",
};

const digit = (c) => c >= 48 && c <= 57;
const accepted = (c) =>
  digit(c) || (c >= 65 && c <= 90) || (c >= 96 && c <= 126);

export function checkEditor(steps, i, ram, check) {
  const at = (n) => steps[i + n];
  const pc = at(0)[0];
  const acc = at(0)[3] & 255;
  const state = ram[0x31];
  const mode = ram[0x60];
  const code = ram[0x2f];
  const word = (a) => (ram[a] << 8) | ram[a + 1];
  const pointer = (n) => word(0x66 + n * 2);
  const dest = (n) => at(n)[1];
  const after = (n) => at(n)[4] & 255;
  const store = (n, addr, byte) =>
    at(n).at(-5) === 1 && at(n).at(-4) === addr && at(n).at(-1) === byte;
  const slot = (n, address, byte) =>
    at(n)[2] === 4 && at(n)[7] === address && at(n)[8] === byte;
  function find(target, start, span) {
    for (let n = start; n <= start + span && i + n < steps.length; n++)
      if (at(n)[0] === target) return n;
    throw Error(
      "Expected $" + target.toString(16) + " after step " + (i + start),
    );
  }
  function pointerStep(n, index, delta) {
    const addr = 0x66 + index * 2;
    const before = pointer(index);
    const value = (before + delta) & 65535;
    check(store(n, addr + 1, value & 255));
    if ((before ^ value) & 0xff00) check(store(n + 5, addr, value >> 8));
  }

  switch (pc) {
    case 0xd1d:
      check(!acc && dest(2) === (mode === 2 ? 0xd23 : 0xd00));
      if (mode === 2) check(store(3, 0x60, 0) && dest(4) === 0xd00);
      break;
    case 0xd27: {
      const row = ram[0x55],
        col = ram[0x53];
      let n = 0;
      for (let k = 0; k <= row + col; k++) {
        n = find(0xc38, n + 1, 50);
        check(at(n)[7] === 5 && at(n)[9] === (!k ? 1 : k <= row ? 10 : 9));
      }
      n = find(0xd46, n + 1, 25);
      check((at(n)[3] & 0x2ff) === 512);
      break;
    }
    case 0xfdc:
      check(!acc && dest(2) === (state === 1 ? 0xfe2 : 0xfeb));
      if (state === 1) {
        const saved = pointer(17);
        check(store(5, 0x84, saved >> 8) && store(7, 0x85, saved & 255));
        const hi = find(0x20a5, 9, 25),
          lo = find(0x20ab, hi, 8);
        check(store(hi, 0x6a, saved >> 8) && store(lo, 0x6b, saved & 255));
        check(store(find(0xffb, lo, 4), 0x5e, 0));
        check((at(find(0xf21, lo, 12))[3] & 255) === 12);
      }
      break;
    case 0x1020: {
      const reject = (state & 15) >= 2;
      check(!acc && dest(2) === (reject ? 0x1016 : 0x1025));
      if (reject) break;
      const same = ram[0x84] === ram[0x88];
      check(dest(8) === (same ? 0x102e : 0x1038));
      if (same)
        check(dest(14) === (pointer(15) === pointer(17) ? 0x1018 : 0x1038));
      if (pointer(15) !== pointer(17)) {
        const value = ram[(pointer(15) - 1) & 65535];
        const fetched = find(0x1041, 9, 65);
        check(store(fetched, 0x2f, value));
        check(dest(fetched + 3) === (value === 33 ? 0x1072 : 0x1047));
        if (value !== 33)
          check(dest(fetched + 6) === (ram[0x53] ? 0x1053 : 0x104c));
      }
      break;
    }
    case 0x1053: {
      const token = code >= 0xd0;
      check(!acc && dest(2) === (token ? 0x105c : 0x1058));
      const width = token ? at(6)[8] : 1;
      if (token) check(slot(6, 0xb00 + ((code + 0xb5) & 255), width));
      const column = (ram[0x53] - width) & 255;
      check(store(token ? 8 : 4, 0x26, width));
      check(store(token ? 11 : 8, 0x53, column));
      let n = find(0x1068, 9, 100 + 50 * (column + ram[0x55]));
      for (let k = width; k; --k) {
        check(dest(n) === 0x106a);
        const emit = find(0xc38, n, 40);
        check(at(emit)[7] === 5 && at(emit)[9] === 32);
        n = find(0x1068, emit, 12);
      }
      check(dest(n) === 0x1079);
      break;
    }
    case 0x1072:
      check(
        !acc &&
          store(1, 0x53, ram[0x54]) &&
          store(3, 0x55, (ram[0x55] - 1) & 255),
      );
      check(dest(4) === 0xd27);
      break;
    case 0x10cb:
      check(!acc && dest(1) === [0x10d3, 0x10d3, 0x10df, 0x1015][state]);
      if (state < 2) {
        const blocked = ram[0x5e] & 15;
        check(dest(4) === (blocked ? 0x1017 : 0x10d8));
        if (!blocked)
          check(
            dest(find(0x10dd, 5, 45)) ===
              (pointer(2) === pointer(14) ? 0x1019 : 0x10df),
          );
      }
      break;
    case 0x20d5: {
      let end = 1;
      while (end <= 26 && ![0x20e8, 0x20ec].includes(at(end)[0])) ++end;
      check(end <= 26);
      check(store(1, 0x20, acc) && Boolean(at(end)[3] & 512) === accepted(acc));
      break;
    }
    case 0x22f2:
      check(!acc && dest(2) === (state === 1 ? 0x22fa : 0x22f8));
      if (state === 1) check(store(4, 0x31, 1));
      break;
    case 0x25a5:
      check(!acc && dest(2) === (mode & 15 ? 0x25ad : 0x25aa));
      if (mode & 15) check(dest(3) === 0x2231);
      break;
    case 0x2659: {
      const n = find(0x265e, 1, 22);
      check(dest(n) === (mode & 15 ? 0x2660 : 0x2668));
      if (mode & 15) {
        const match = ((pointer(2) + 1) & 65535) === pointer(14);
        const j = find(0x2664, n, 45);
        check(dest(j) === (match ? 0x2666 : 0x2668));
        if (match) check(store(j + 1, 0x60, 0));
      }
      break;
    }
    case 0x26bb: {
      const source = pointer(9);
      const target = pointer(2);
      check(!acc && dest(2) === (source >= 256 ? 0x26c8 : 0x26c1));
      if (source < 256) check(dest(5) === (source === 0xa8 ? 0x26c7 : 0x26c8));
      if (source === 0xa8) break;
      const n = find(0x205c, 3, 16);
      pointerStep(n, 2, -1);
      const j = find(0x205c, n + 1, 16);
      pointerStep(j, 9, -1);
      const copied = find(0x223f, j, 42);
      check(store(copied, (target - 1) & 65535, ram[(source - 1) & 65535]));
      break;
    }
    case 0x270d: {
      const record = (pointer(2) - word(0x8c)) & 65535;
      const borrow = ram[0x6b] < ram[0x8d];
      const low = find(0x2717, 0, 40);
      check(
        store(low, 0x75, record & 255) &&
          dest(low + 1) === (borrow ? 0x271b : 0x271c),
      );
      check(store(find(0x2722, low, 8), 0x74, record >> 8));
      let next = low;
      let address = pointer(3);
      function append(pair) {
        for (const byte of [pair >> 8, pair & 255]) {
          next = find(0x223f, next + 1, 50);
          check(store(next, address++, byte));
        }
      }
      append(record);
      let start = pointer(11),
        letter = false;
      for (let k = pointer(9) - 1; k >= 0; --k) {
        const c = ram[k];
        next = find(0x2734, next + 1, 120);
        check((at(next)[3] & 255) === c);
        if (!accepted(c)) break;
        if (!digit(c) || !letter) start = k;
        if (!digit(c)) letter = true;
      }
      next = find(0x273a, next, 32);
      append(start);
      break;
    }
    case 0x2747:
      check(!acc && dest(2) === (ram[0x64] & 15 ? 0x2750 : 0x274c));
      pointerStep(find(0x205c, 3, 36), 10, -1);
      break;
    case 0x27b2:
      check(acc === code >> 4 && dest(0) === 0x2700 + classes[acc]);
      break;
    case 0x27e7: {
      const index = (code + 0x50) & 255;
      const byte = characters.charCodeAt(code & 15);
      check(!acc && code >> 4 === 12);
      check(slot(4, 0x2834 + index, lengths[index]));
      const moved = find(0x203b, 7, 20);
      pointerStep(moved, 2, lengths[index]);
      const table = find(0x2981, moved, 20);
      check(slot(table, 0x2983 + (code & 15), byte));
      check(store(table + 2, 0x2f, byte));
      check(store(find(0x223f, table, 30), pointer(9), byte));
      break;
    }
    case 0x2830:
      check(acc < 32 && slot(1, 0x2834 + acc, lengths[acc]));
      break;
    case 0x2865: {
      check(!acc && store(1, 0x7a, 14) && store(2, 0x7b, 0));
      let n = 3,
        cursor = 0xe00;
      for (;;) {
        n = find(0x286f, n, 80);
        if (cursor === pointer(3)) {
          check(dest(n) === 0x2881);
          break;
        }
        check(cursor + 4 <= pointer(3) && dest(n) === 0x2871);
        n = find(0x2879, n, 150);
        if (word(cursor) === pointer(7)) {
          check(dest(n) === 0x2889);
          break;
        }
        check(dest(n) === 0x287b);
        cursor += 4;
      }
      break;
    }
    case 0x2889: {
      let start = word(pointer(10)),
        out = pointer(9),
        n = 1;
      const numeric = digit(ram[start]);
      for (;;) {
        const c = ram[start];
        n = find(0x2895, n, 150);
        check(dest(n) === (accepted(c) ? 0x2899 : 0x2897));
        if (!accepted(c)) break;
        if (!digit(c)) {
          n = find(0x28a0, n, 22);
          check(dest(n) === (numeric ? 0x2883 : 0x28a2));
          if (numeric) break;
        }
        n = find(0x223f, n, 50);
        check(store(n, out++, c));
        ++start;
      }
      const end = find(0x2883, n, 3);
      check(dest(end) === 0x202a);
      break;
    }
    case 0x28b2:
      check(digit(code) && dest(2) === (ram[0x24] ? 0x28a2 : 0x28b6));
      if (!ram[0x24]) check(store(4, 0x25, 1));
      break;
    case 0x28ba: {
      const named = (code >= 0x81 && code <= 0x89) || code === 0x8f;
      check(code >> 4 === 8 && ram[24] === code);
      check(dest(2) === (code === 0x8f ? 0x28cb : 0x28bf));
      if (code > 0x89 && code !== 0x8f) check(dest(6) === 0x28cd);
      else if (code !== 0x8f) check(dest(8) === (named ? 0x28cb : 0x28cd));
      break;
    }
    case 0x297d:
      check(slot(2, 0x2983 + (acc & 15), characters.charCodeAt(acc & 15)));
      break;
    default:
      throw Error("Unchecked editor algorithm");
  }
}
