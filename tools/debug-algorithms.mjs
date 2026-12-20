// The same physical key can supply two different characters. These
// are seven-bit values in contact order before output adds its tag.
const letters = [
  0x6a, 0x63, 0x75, 0x4b, 0x45, 0x48, 0x67, 0x7b, 0x7d, 0x7a, 0x58, 0x66, 0x79,
  0x42, 0x41, 0x70, 0x50, 0x4f, 0x6c, 0x64, 0x76, 0x7c, 0x7e, 0x43, 0x4d, 0x69,
  0x54, 0x78, 0x62, 0x60, 0x71,
];
const run = [
  0xbe, 0xbe, 0xbf, 0xc0, 0x2b, 0xbd, 0x2b, 0x2b, 0xc6, 0xc9, 0xca, 0xcb, 0xd0,
  0xd1, 0xd2, 0x2b,
];
const listing = [
  0x08, 0x08, 0x51, 0x51, 0x51, 0x51, 0x51, 0x51, 0x08, 0x56, 0x93, 0x93, 0x5a,
  0x51, 0x51, 0x51,
];

export function checkDebugTables(rom) {
  function expect(at, bytes) {
    for (const [i, b] of bytes.entries())
      if (rom[at + i] !== b)
        throw Error("Unexpected trainer byte at $" + (at + i).toString(16));
  }
  expect(0xe20, [0x5f]);
  expect(0xe2c, letters);
  expect(0xe6c, [0x26, 0x3b]);
  expect(0xeac, [0x4a]);
  expect(0xec7, [0x58]);
  // ADD.H A0 supplies a four-bit index at $2918. The preceding
  // ADD.H A0 saves the same class at $52 for the later dispatch.
  expect(0x2913, [0xa0, 0x25, 0x52, 0, 0, 0xa0, 0x30, 0x29, ...run]);
  expect(0x293d, [0x24, 0x52, 0x30, 0x29, ...listing]);
  expect(0x2956, [0x23, 0x2c, 0x2f, 0x52]);
}

export const debugAlgorithms = {
  0xe6c:
    "contact ← ACC including bit seven\nreturn ROM[$0E00 + contact]\n$36 and $C7 both give $58\n$2C gives $6A (Й), $AC gives $4A (J)",
  0x23ca:
    "if low(workspace_mode) ≠ 0 and pointer_0 = saved_stack\n  if low(workspace_depth) = 0 pop pointer_1, report and exit\n  clear workspace_mode\npop pointer_1 and advance the grammar cursor\n$23D6 skips the low comparison on different pages",
  0x2463:
    "if low(workspace_mode) = 0\n  saved_stack ← pointer_0\n  workspace_mode ← 1\nreturn through the pointer flag test at $2381",
  0x2476:
    "if workspace_depth = 0 save pointer_2 at $8E\nworkspace_depth ← byte(workspace_depth + 1)\npush pointer_2 then saved_stack, low byte first\ncontinue through $2411 unless the pushes fail",
  0x2490:
    "saved_stack ← pop_word()\npointer_2 ← pop_word()\nworkspace_depth ← byte(workspace_depth − 1)\nadvance to the next grammar action",
  0x24ae:
    "clear the shared counter at $43\ncontinue at $2411\n$24F0 counts name characters, $2549 accumulates decimal digits",
  0x24b2:
    "saved_marker, saved_class ← pop two bytes\nif boolean_marker ≠ 0\n  accept exactly when boolean_class = saved_class\nelse\n  boolean_marker ← saved_marker\n  accept if saved_marker = 0 or boolean_class ≠ 0\naccept → $2411, reject → $24C4",
  0x24c4:
    "if low(workspace_mode) or low(workspace_depth)\n  set workspace_flag and retry through $250C\nelse call П10 to report the octal grammar position",
  0x24c7:
    "boolean_marker ← pop_byte()\ndiscard saved class, advancing pointer zero again\nif boolean_marker = 0 accept at $2411\nelse W2 ← boolean_class ≥ 1  (full byte)\nif W2 accept, else jump through $24D8 to $24C4",
  0x24da:
    "boolean_marker ← pop_byte()\nboolean_class ← pop_byte()\nresume grammar actions at $2411",
  0x24e4:
    "push boolean_class then boolean_marker\nafter both pushes clear boolean_marker and workspace_mode\nresume grammar actions at $2411",
  0x24f0:
    "old ← name_length\nname_length ← byte(old + 1)\nW1 ← low(old) = 15\nif W1 reject this match at $24C4\nelse advance the grammar cursor",
  0x290a:
    "code ← RAM[pointer_2]\nA0, execution_code ← code\nA4 ← low(code), code_high ← high(code)\nadvance pointer_2 with carry\ntransfer to $2900 + ROM[$291B + code_high]",
  0x292b:
    "if listing_mode ≠ 2 poll before the next code\nif low(evaluation_flag) ≠ 0 clear the flag and poll\nA0 ← execution_code\n0,1,8 skip   9 emit comma   A,B unpack quotes\nC use the $2983 table   other classes emit A0",
  0x2956:
    "ACC ← $2C\ncall $2187 to emit a comma in П10\nresume polling in П9 at $2908",
  0x2993:
    "A0 ← A0 & $7F\nif A0 ≠ $22 emit the untagged byte\npoll before executing the next code",
  0x2ddc:
    "pointer_4.low ← RAM[pointer_2]\nadvance pointer_2\nBF ← RAM[pointer_2]\nadvance pointer_2 again and return BF in ACC",
  0x2de2:
    "if boolean_class ≠ 0 set boolean_marker to $80\notherwise preserve the current marker\nresume the translation action loop",
  0x2ef9:
    "enter with ACC zero from $2ED1 or $2EF3\nworkspace_flag ← 1\nadvance through $2E7C with ACC zero\nthe next descriptor uses failed-match routing at $2394",
  0x37dc:
    "clear the expression class at $3C and $3D\npreserve the Boolean byte in $42\nresume the precedence test with ACC zero",
  0x3879:
    "advance pointer zero by one\nretreat pointer three by one modulo 65536\nRAM[$3B] ← RAM[pointer_3]\nW1 ← boolean_value = 0\nif W1 take the jump through $3869\nelse skip its three bytes via $36DA",
  0x38d7:
    "TRUE from slot $38A1\nACC ← 1\nfall through to $38D8",
  0x38d8:
    "boolean_value ← ACC  (0 from slot $38A3, 1 via $38D7)\nRAM[$3C] ← $20\ncontinue at $380B with ACC zero",
  0x3659:
    "control ← RAM[$44]\nif bit six clear bind at pointer two\nelse if bit five clear skip the pair\nelse follow its link and bind at the payload",
  0x3667:
    "word ← big-endian address at pointer two\nrestore pointer two after the read\npointer four ← word + 2 modulo 65536\nstore pointer three through four\nreserve one byte $FF and skip the original pair",
  0x36c1:
    "end ← little-endian word at pointer_2\npointer_2 ← word(pointer_2 + 2)\npointer_4 ← end\nif low(listing_mode) ≥ 2 compare the cursors at $36CE\nelse copy end to pointer_2 and continue at $3651",
  0x36ce:
    "equal pages  W1 ← offset four < offset two\nother pages  W1 ← low(page two) ≥ low(page four)\nif W1 clear return to the ordinary listing at $3651\nelse list one preceding byte through $36D4",
  0x36d4:
    "BF ← RAM[pointer four], zero outside installed RAM\nadvance pointer four\nif mode.low ≥ 2 emit BF as an encoded character and set evaluation_flag\nrepeat the comparison with pointer two unchanged",
};

export function checkDebug(steps, i, ram, check) {
  const at = (n) => steps[i + n];
  const pc = at(0)[0],
    acc = at(0)[3] & 255;
  const dest = (n) => at(n)[1];
  const before = (n) => at(n)[3] & 255;
  const after = (n) => at(n)[4] & 255;
  const store = (n, address, value) =>
    at(n).at(-5) === 1 && at(n).at(-4) === address && at(n).at(-1) === value;
  const dispatch = (n, slot, value) =>
    at(n)[2] === 3 &&
    at(n)[7] === slot &&
    at(n)[8] === value &&
    dest(n) === 0x2900 + value;
  const word = (address) => (ram[address] << 8) | ram[address + 1];
  const top = word(0x66),
    mode = ram[0x35] & 15,
    depth = ram[0x37],
    input = word(0x6a);
  function find(target, start, span) {
    for (let n = start; n <= start + span && i + n < steps.length; n++)
      if (at(n)[0] === target) return n;
    throw Error(
      "Missing $" + target.toString(16) + " after step " + (i + start),
    );
  }
  function written(target, address, value, start = 0) {
    const n = find(target, start, 180);
    check(store(n, address, value));
    return n + 1;
  }
  function push(values, pair) {
    let j = 0;
    for (const [index, byte] of values.entries()) {
      const address = (top - index - 1) & 65535;
      if (!pair || index % 2) {
        const test = pair ? 0x2168 : 0x20c1;
        const collision = word(0x6c) >= address;
        const k = find(test, j, 96);
        check(dest(k) === (collision ? (pair ? 0x2173 : 0x20c8) : test + 2));
        if (collision) return null;
        j = k + 1;
      }
      j = written(0x223f, address, byte, j);
    }
    return j;
  }
  switch (pc) {
    case 0xe6c: {
      const mapped =
        acc >= 0x2c && acc <= 0x4a
          ? letters[acc - 0x2c]
          : { 32: 0x5f, 172: 0x4a, 199: 0x58 }[acc];
      check(
        at(0)[2] === 4 &&
          at(0)[7] === 0xe00 + acc &&
          after(0) === at(0)[8] &&
          (mapped === undefined || mapped === after(0)),
      );
      break;
    }
    case 0x23ca: {
      const saved = word(0x8c);
      check(!acc && dest(2) === (mode ? 0x23cf : 0x23e8));
      if (mode) {
        const different = ram[0x66] !== ram[0x8c];
        check(dest(8) === (different ? 0x23e8 : 0x23d8));
        if (!different) check(dest(14) === (saved === top ? 0x23e1 : 0x23e8));
        if (saved === top) {
          check(dest(17) === (depth & 15 ? 0x23e6 : 0x23ee));
          if (depth & 15) check(store(18, 0x35, 0));
        }
      }
      const returning = !(mode && saved === top && !(depth & 15));
      const high = written(0x217a, 0x68, ram[top]);
      const low = written(0x2183, 0x69, ram[top + 1], high);
      const end = find(returning ? 0x23ec : 0x23f2, low, 24);
      check(dest(end) === (returning ? 0x237f : 0x26a6));
      break;
    }
    case 0x2463:
      check(!acc && dest(2) === (mode ? 0x2473 : 0x2468));
      if (!mode)
        check(
          store(4, 0x8c, ram[0x66]) &&
            store(6, 0x8d, ram[0x67]) &&
            store(8, 0x35, 1),
        );
      check(dest(mode ? 3 : 9) === 0x2381);
      break;
    case 0x2476: {
      check(!acc && dest(2) === (depth ? 0x2483 : 0x247b));
      if (!depth) check(store(4, 0x8e, ram[0x6a]) && store(6, 0x8f, ram[0x6b]));
      check(store(depth ? 4 : 8, 0x37, (depth + 1) & 255));
      const end = push([ram[0x6b], ram[0x6a], ram[0x8d], ram[0x8c]], true);
      if (end !== null) check(dest(find(0x248e, end, 16)) === 0x2411);
      break;
    }
    case 0x2490: {
      let j = 0;
      for (const [k, address] of [0x8c, 0x8d, 0x6a, 0x6b].entries())
        j = written(k % 2 ? 0x2183 : 0x217a, address, ram[top + k], j);
      const end = written(0x249a, 0x37, (depth - 1) & 255, j);
      check(!acc && dest(end) === 0x2411);
      break;
    }
    case 0x24ae:
      check(!acc && store(0, 0x43, 0) && dest(1) === 0x2411);
      break;
    case 0x24b2: {
      const marked = ram[0x3b] !== 0;
      const prior = ram[top];
      const cls = ram[0x3c];
      check(!acc && dest(2) === (marked ? 0x24b8 : 0x24c7));
      if (marked) {
        const j = find(0x24bc, 3, 68);
        check(
          store(j, 0x20, ram[top + 1]) &&
            dest(j + 4) === (cls === ram[top + 1] ? 0x2411 : 0x24c4),
        );
      } else {
        const j = written(0x24c9, 0x3b, prior);
        const k = find(0x24d1, j, 25);
        check(dest(k) === (prior ? 0x24d3 : 0x2411));
        if (prior) check(dest(k + 3) === (cls ? 0x2411 : 0x24d8));
      }
      break;
    }
    case 0x24c4: {
      const branch = mode ? 3 : 6;
      check(
        !acc &&
          dest(0) === 0x269c &&
          dest(branch) === (mode || depth & 15 ? 0x26aa : 0x26a6),
      );
      if (mode || depth & 15)
        check(dest(branch + 2) === 0x250c && store(branch + 4, 0x36, 1));
      else check(dest(branch + 1) === 0x213f && dest(branch + 3) === 0xd7b);
      break;
    }
    case 0x24c7: {
      const prior = ram[top], value = ram[0x3c];
      const j = written(0x24c9, 0x3b, prior);
      const k = find(0x24d1, j, 25);
      check(!acc && dest(k) === (prior ? 0x24d3 : 0x2411));
      if (prior) {
        const flags = at(k + 3)[3];
        check(at(k + 2)[0] === 0x24d5 && before(k + 2) === value);
        check((flags & 255) === ((value - 1) & 255));
        check(Boolean(flags & 256) === Boolean(value & 15));
        check(Boolean(flags & 512) === Boolean(value));
        check(dest(k + 3) === (value ? 0x2411 : 0x24d8));
      }
      break;
    }
    case 0x24da: {
      const j = written(0x24dc, 0x3b, ram[top]);
      const k = written(0x24e0, 0x3c, ram[top + 1], j);
      check(!acc && dest(k) === 0x2411);
      break;
    }
    case 0x24e4: {
      const j = push([ram[0x3c], ram[0x3b]], false);
      if (j !== null) {
        const k = written(0x24ec, 0x3b, 0, j);
        check(!acc && store(k + 1, 0x35, 0) && dest(k + 2) === 0x2411);
      }
      break;
    }
    case 0x24f0: {
      const old = ram[0x43],
        carry = (old & 15) === 15;
      check(!acc && after(0) === old && store(1, 0x43, (old + 1) & 255));
      check(
        !!(at(1)[4] & 256) === carry && dest(2) === (carry ? 0x24c4 : 0x24f5),
      );
      if (!carry) check(dest(3) === 0x2411);
      break;
    }

    case 0x290a: {
      const code = ram[input],
        high = code >> 4;
      const j = written(0x290e, 0x40, code);
      check(!acc && store(j + 1, 0x1c, code & 15) && store(j + 4, 0x52, high));
      const k = written(0x2002, 0x6b, (input + 1) & 255, j);
      if ((input & 255) === 255)
        check(store(k + 2, 0x6a, ((input + 1) >> 8) & 255));
      check(dispatch(find(0x2919, k, 12), 0x291b + high, run[high]));
      break;
    }
    case 0x292b: {
      const debug = ram[0x58] === 2;
      check(!acc && dest(2) === (debug ? 0x2931 : 0x2908));
      if (!debug) break;
      const skip = ram[0x33] & 15;
      check(dest(5) === (skip ? 0x2936 : 0x293a));
      if (skip) check(store(6, 0x33, 0) && dest(7) === 0x2908);
      else {
        const high = ram[0x40] >> 4;
        check(
          ram[0x52] === high &&
            store(7, 0x18, ram[0x40]) &&
            dispatch(9, 0x2941 + high, listing[high]),
        );
      }
      break;
    }
    case 0x2956:
      check(
        !acc &&
          ram[0x40] >> 4 === 9 &&
          dest(1) === 0x2952 &&
          before(2) === 0x2c &&
          dest(2) === 0x2187 &&
          dest(4) === 0xcae,
      );
      break;
    case 0x2993: {
      const byte = ram[0x18] & 127;
      check(
        !acc &&
          store(2, 0x18, byte) &&
          dest(5) === (byte === 0x22 ? 0x2908 : 0x299c),
      );
      if (byte !== 0x22) check(dest(6) === 0x2951 && before(8) === byte);
      break;
    }
    case 0x2ddc: {
      const k = written(0x36f9, 0x6f, ram[input]);
      const j = written(0x2002, 0x6b, (input + 2) & 255, k);
      check(!acc && before(find(0x2de1, j, 18)) === ram[input + 1]);
      break;
    }
    case 0x2de2:
      check(!acc && dest(2) === (ram[0x3c] ? 0x2de8 : 0x2d1c));
      if (ram[0x3c]) check(store(4, 0x3b, 0x80) && dest(5) === 0x2d1c);
      break;
    case 0x2ef9:
      check(!acc && after(0) === 1 && store(1, 0x36, 1));
      check(!after(1) && dest(2) === 0x2e7c);
      break;
    case 0x37dc:
      check(!acc && store(0, 0x3c, 0) && store(1, 0x3d, 0));
      check(!after(1) && dest(2) === 0x373f);
      break;
    case 0x3879: {
      const from = (word(0x6c) - 1) & 65535;
      const j = written(0x387d, 0x3b, ram[from]);
      const zero = ram[0x42] === 0;
      check(!acc && dest(0) === 0x2025);
      check(after(j) === ram[0x42] && Boolean(at(j + 2)[3] & 256) === zero);
      check(dest(j + 2) === (zero ? 0x3869 : 0x3885));
      if (!zero) check(dest(j + 3) === 0x36da);
      break;
    }
    case 0x38d7:
      check(!acc && after(0) === 1 && dest(0) === 0x38d8);
      break;
    case 0x38d8:
      check((acc === 0 || acc === 1) && store(0, 0x42, acc));
      check(store(2, 0x3c, 32) && !after(2) && dest(3) === 0x380b);
      break;
    case 0x3659: {
      const flags = ram[0x44];
      check(!acc && dest(4) === (flags & 64 ? 0x3663 : 0x365d));
      if (flags & 64) check(dest(9) === (flags & 32 ? 0x3667 : 0x364f));
      break;
    }
    case 0x3667: {
      const link = word(input);
      const field = (link + 2) & 65535;
      const value = word(0x6c);
      check(!acc && before(1) === 0x42 && dest(1) === 0x2964);
      let n = written(0x2807, 0x6e, link >> 8);
      n = written(0x2811, 0x6f, link & 255, n);
      n = written(0x203b, 0x6f, field & 255, n);
      n = written(0x223f, field, value >> 8, n);
      n = written(0x223f, (field + 1) & 65535, value & 255, n);
      written(0x223f, value, 255, n);
      break;
    }
    case 0x36c1: {
      const end = ram[input] + 256 * ram[input + 1];
      check(!acc && ram[0x40] === 0x8e);
      const j = written(0x36c3, 0x6e, end >> 8);
      const debug = (ram[0x58] & 15) >= 2;
      check(dest(j + 2) === (debug ? 0x36ce : 0x36ca));
      if (!debug) {
        const high = written(0x20a5, 0x6a, end >> 8, j);
        const low = written(0x20ab, 0x6b, end & 255, high);
        const test = find(0x36cc, low, 5);
        check(!(at(test)[3] & 256) && dest(test) === 0x3651);
      }
      break;
    }
    case 0x36ce: {
      const left = word(0x6e),
        diff = ram[0x6a] - ram[0x6e];
      const cmp = diff !== 0 ? diff & 255 : Number(left >= input);
      const less =
        diff !== 0 ? (ram[0x6e] & 15) <= (ram[0x6a] & 15) : left < input;
      const k = find(0x36d2, 2, 34);
      check(!acc && before(1) === 0x42 && dest(1) === 0x2082);
      check(
        before(k) === cmp &&
          !!(at(k)[3] & 256) === less &&
          dest(k) === (less ? 0x36d4 : 0x3651),
      );
      break;
    }
    case 0x36d4: {
      const offset = word(0x6e);
      const byte = ram[offset];
      const read = find(0x2133, 1, 25);
      const j = find(0x36d6, read, 40);
      check(!acc && at(read).at(-4) === offset && at(read).at(-1) === byte);
      check(dest(j) === 0x331f);
      const emit = (ram[0x58] & 15) >= 2;
      check(dest(j + 3) === (emit ? 0x3324 : 0x332a));
      if (emit) {
        check(before(j + 5) === byte);
        check(store(find(0x3328, j + 5, 4096), 0x33, 1));
      }
      check(dest(find(0x36d8, j + 1, 4100)) === 0x36ce);
      break;
    }
    default:
      throw Error("Unchecked trainer algorithm");
  }
}
