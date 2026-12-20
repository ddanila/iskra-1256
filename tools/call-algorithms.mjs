// Compare the lookup against the spellings, independently of the
// increment-and-skip sequence used by the firmware.
const builtins =
  "ARCSIN ARCCOS ARCTAN SH CH TH SQRT EXP SIN COS TAN LN ABS SIGN ENTIER".split(
    " ",
  );
const priorities = [
  1, 12, 12, 12, 12, 1, 1, 1, 12, 1, 11, 1, 1, 10, 1, 10, 1, 1, 1, 1, 1, 2, 2,
  1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 8, 1, 1, 1, 1, 0, 1, 10, 9, 8, 9, 8, 8, 1,
  1, 1, 1, 0, 3, 4, 5, 6, 7, 1, 1, 8, 2, 8,
];
// The low table ends with the priority of END and the remaining D
// actions, up to $393F. The stack index has no mask beyond byte width.
const outside = new Map([[0x80, 0x6c], [0x99, 0x30], [0xb0, 0x93]]);
const typeBit = (index) => (index < 13 ? 16 : 0);
export function checkCallTables(rom) {
  function verify(start, expected) {
    for (const [i, byte] of expected.entries())
      if (rom[start + i] !== byte)
        throw Error(
          "Unexpected call or priority byte at $" + (start + i).toString(16),
        );
  }
  verify(
    0x2b00,
    Array.from(builtins.join(""), (x) => x.charCodeAt(0)),
  );
  verify(
    0x2b37,
    builtins.map((s, i) => s.length | typeBit(i)),
  );
  verify(0x2b87, [0xc3, 0xc5, 0x83, 0x6c, 0x2d, 0xc4, 0x23, 0x37, 0x83, 0x26]);
  verify(0x2b9f, [0x85, 0x26]);
  verify(0x3900, priorities);
  for (const [index, byte] of outside) verify(0x3900 + index, [byte]);
  verify(0x394b, [0x24, 0x47, 0x26, 0x25, 0x43]);
  verify(0x3956, [0xb5, 0x26, 0x76, 0x2e, 0x9c]);
}

export const callAlgorithms = {
  0x2b87:
    "for each built-in in spelling order\n  compare length with low($43)\n  compare bytes from pointer_10\n  if equal set $44 to the index plus the type bit and $51 to one, then return\n  skip the rest of the spelling\nB3 ← 15 on exhaustion",
  0x3100:
    "if tag bit 7 is clear\n  if BD ≠ 0 and class ≠ 1 report 0057\n  otherwise reuse via $3072\nelse if B6 and $3A are nonzero bind at $310C\nelse reuse via $3072",
  0x2add:
    "if named and (class ≠ 4 or low(argument_count) ≠ 0)\n  require matching classes at $2A76\nelse compare the Boolean flags directly at $2A86",
  0x3223:
    "pointer_4 ← pointer_7\nif BA = 0\n  $51 ← low(BF)\n  argument_count ← low(control_flags)\n  BA ← 1\nfollow the next record without replacing the first count",
  0x350f:
    "if BA ≠ 0\n  if argument_count ≠ 1 report 0063 and restart RUN\n  otherwise trace the name in mode one\nstack the flag at $3A and the built-in class",
  0x386c:
    "if language_mode = 0 resume the ALGOL block at $380B\nelse enter the FORTRAN return at $3598\n  priority ← 1\n  continuation ← 2\n  compare the next stack byte",
  0x3949:
    "$4D ← ACC\n$43 ← ROM[$3900 + current_byte]\ncompare the stacked priority at $3950",
  0x3950:
    "operator ← RAM[stack_pointer]\nadvance stack_pointer by one\npriority ← ROM[$3900 + operator] even above $393F\nif priority ≥ RAM[$43] dispatch on operator.high\nelse undo the pop and dispatch on RAM[$4D]",
  0x3a51:
    "if priority ≠ 2 read the scalar at pointer_7\nelse keep the destination without reading it\ncompare the next stack byte",
  0x3bc1:
    "if $3A = 0 continue at $3BCF\nif actual_class ≠ 4 read the typed value\nelse undo the stack pop, set $33 to one and $3A to zero\n  keep pointer_4 on the formal and set up a call via $353A",
  0x3e8d:
    "end ← ACC (7 or 15)\nsrc ← word at RAM[A2]\nfor each pair of precision digits\n  RAM[end] ← RAM[src]\n  advance src, carrying into its high byte\n  a missing memory page returns zero\n  decrease end by one\nclear the remaining bytes of that group of eight in П10\nrestore the source page\nread the next byte as B2 (first group) or B3 (second)",
  0x3bee:
    "if incoming priority = 2\n  defer the assignment by putting the stack byte back\n  dispatch the next action at $395D\nelse restore the destination and flags\n  write the value and unpack the next flags",
};

export function checkCall(steps, i, ram, check, capacity = 65536) {
  const at = (n) => steps[i + n],
    dest = (n) => at(n)[1],
    before = (n) => at(n)[3] & 255;
  const pc = at(0)[0],
    acc = before(0);
  const stored = (n, addr, val) =>
    at(n).at(-5) === 1 && at(n).at(-4) === addr && at(n).at(-1) === val;
  const slot = (n, addr, val) => at(n)[7] === addr && at(n)[8] === val;
  const word = (addr) => (ram[addr] << 8) | ram[addr + 1];
  function find(site, from, span) {
    for (let n = from; n <= from + span && i + n < steps.length; n++)
      if (at(n)[0] === site) return n;
    throw Error(
      "Missing $" +
        site.toString(16) +
        " after $" +
        pc.toString(16) +
        " step " +
        (i + 1),
    );
  }
  function undo(n) {
    const sp = word(0x66);
    check(dest(n) === 0x2064);
    check(stored(find(0x205c, n + 1, 12), 0x67, (sp - 1) & 255));
    if (!(sp & 255))
      check(stored(find(0x2062, n + 1, 21), 0x66, ((sp >> 8) - 1) & 255));
  }
  switch (pc) {
    case 0x2b87: {
      const size = ram[0x43] & 15,
        src = word(0x7a);
      const query = String.fromCharCode(
        ...Array.from({ length: size }, (_, k) => ram[(src + k) & 65535]),
      );
      const match = builtins.indexOf(query);
      check(!acc && stored(0, 35, 0) && stored(1, 37, 0));
      let n = 2,
        base = 0;
      for (const [index, name] of builtins.entries()) {
        check(
          at(n)[0] === 0x2b89 &&
            dest(n + 2) === 0x2b8d &&
            slot(n + 5, 0x2b37 + index, name.length | typeBit(index)),
        );
        n = find(0x2b99, n + 6, 10);
        check(dest(n) === (size === name.length ? 0x2b9b : 0x2bc5));
        if (size === name.length) {
          for (let k = 0; k < size; k++) {
            n = find(0x2ba0, n + 1, 110);
            check(slot(n, 0x2b00 + base + k, name.charCodeAt(k)));
            n = find(0x2ba8, n + 1, 36);
            const equal = name[k] === query[k];
            check(dest(n) === (equal ? 0x2baa : 0x2bc5));
            if (!equal) break;
          }
        }
        if (index === match) {
          n = find(0x2bb5, n, 40);
          check(
            stored(n, 60, 0) &&
              stored(n + 3, 61, typeBit(index)) &&
              stored(n + 6, 68, index | typeBit(index)) &&
              stored(n + 8, 81, 1),
          );
          break;
        }
        base += name.length;
        n = find(0x2bc5, n, 25);
        check(stored(n + 1, 35, index + 1) && stored(n + 4, 37, base));
        n += 6;
      }
      if (match === -1) check(dest(n + 2) === 0x2bc4);
      break;
    }
    case 0x3100: {
      const unresolved = ram[40],
        edge = ram[45];
      check(!acc && dest(1) === (unresolved ? 0x3103 : 0x3111));
      if (!unresolved) {
        check(dest(3) === (edge ? 0x3114 : 0x3119));
        if (edge)
          check(
            before(6) === (ram[39] ^ 1) &&
              dest(6) === (ram[39] === 1 ? 0x3119 : 0x312f),
          );
      } else {
        check(dest(3) === (ram[38] ? 0x3106 : 0x3119));
        if (ram[38]) check(dest(6) === (ram[58] ? 0x310c : 0x3119));
      }
      break;
    }
    case 0x2add:
      check(!acc && dest(2) === (ram[58] ? 0x2ae3 : 0x2aee));
      if (ram[58]) {
        check(dest(5) === (ram[81] === 4 ? 0x2ae9 : 0x2ada));
        if (ram[81] === 4) check(dest(8) === (ram[78] & 15 ? 0x2ada : 0x2aee));
      }
      break;

    case 0x3223: {
      const high = find(0x20a5, 2, 35);
      check(
        !acc &&
          stored(high, 0x6e, ram[0x74]) &&
          stored(high + 6, 0x6f, ram[0x75]),
      );
      const n = find(0x3229, high + 7, 10);
      check(dest(n) === (ram[42] ? 0x320d : 0x322b));
      if (!ram[42])
        check(
          stored(n + 3, 0x51, ram[47] & 15) &&
            stored(n + 6, 0x4e, ram[68] & 15) &&
            stored(n + 8, 42, 1) &&
            dest(n + 9) === 0x320d,
        );
      break;
    }
    case 0x350f:
      check(!acc && dest(1) === (ram[42] ? 0x3512 : 0x351a));
      if (ram[42]) {
        check(
          before(4) === (ram[78] ^ 1) &&
            dest(4) === (ram[78] === 1 ? 0x3518 : 0x3552),
        );
        if (ram[78] === 1)
          check(
            dest(5) === 0x36ed &&
              dest(8) === (ram[0x58] === 1 ? 0x36f3 : 0x36f7),
          );
        else check(dest(7) === 0x2148 && before(7) === 0x33);
      }
      break;
    case 0x386c:
      check(!acc && dest(2) === (ram[56] ? 0x3872 : 0x380b));
      if (ram[56]) {
        check(
          slot(3, 0x3874, 0x98) &&
            dest(3) === 0x3598 &&
            stored(5, 67, 1) &&
            dest(6) === 0x3943 &&
            stored(8, 77, 2) &&
            dest(9) === 0x3950,
        );
      }
      break;
    case 0x3949: {
      const v = ram[71];
      check(
        stored(0, 77, acc) &&
          v < priorities.length &&
          slot(2, 0x3900 + v, priorities[v]) &&
          stored(3, 67, priorities[v]),
      );
      break;
    }
    case 0x3950: {
      const sp = word(102),
        op = ram[sp],
        incoming = ram[67];
      const inc = find(0x2017, 1, 55),
        out = find(0x3952, inc, 26);
      check(
        !acc &&
          stored(inc, 103, (sp + 1) & 255) &&
          stored(out, 29, op) &&
          stored(out + 2, 30, incoming),
      );
      const priority = priorities[op] ?? outside.get(op);
      check(priority !== undefined && slot(out + 4, 0x3900 + op, priority));
      const diff = priority - incoming;
      check(
        before(out + 6) === (diff & 255) &&
          !!(at(out + 6)[3] & 512) === diff >= 0 &&
          dest(out + 6) === (diff >= 0 ? 0x399c : 0x395b),
      );
      break;
    }
    case 0x3a51:
      check(!acc && dest(2) === (ram[67] === 2 ? 0x3a48 : 0x3a57));
      if (ram[67] !== 2) check(dest(3) === 0x32bd);
      break;
    case 0x3bc1:
      check(!acc && dest(2) === (ram[58] ? 0x3bc7 : 0x3bcf));
      if (ram[58]) {
        check(dest(5) === (ram[81] === 4 ? 0x3bdc : 0x3bcd));
        if (ram[81] === 4) {
          undo(6);
          const n = find(0x3bde, 7, 18);
          check(
            stored(n + 1, 51, 1) &&
              stored(n + 2, 58, 0) &&
              dest(n + 3) === 0x353a &&
              slot(n + 3, 0x3be5, 0x3a),
          );
        } else check(dest(6) === 0x32bd);
      }
      break;
    case 0x3e8d: {
      const first = acc === 7;
      const count = ram[0x5b] / 2;
      const start = word(ram[26]);
      check(
        (first || acc === 15) &&
          count > 0 &&
          count < 8 &&
          Number.isInteger(count),
      );
      check(
        stored(0, 24, acc) &&
          stored(2, 36, count * 2) &&
          stored(5, 25, start >> 8) &&
          stored(9, 26, start & 255),
      );
      // The last installed byte and the first missing byte can occur
      // in one number. In letter-i the operand starts at $0FFF.
      const value = (address) => address < capacity ? ram[address] : 0;
      const read = (n, address) =>
        at(n).at(-5) === (address < capacity ? 0 : 2) &&
        at(n).at(-4) === address &&
        at(n).at(-1) === value(address);
      let n = 10;
      for (let k = 0; k < count; ++k) {
        const src = (start + k) & 65535;
        const carry = (src & 255) === 255;
        check(
          read(n + 2, src) &&
            stored(n + 6, acc - k, value(src)) &&
            stored(n + 8, 26, (src + 1) & 255) &&
            dest(n + 9) === (carry ? 0x3eb7 : 0x3ea3),
        );
        if (carry) {
          check(stored(n + 11, 25, ((src >> 8) + 1) & 255));
          n += 3;
        }
        check(
          stored(n + 11, 24, (acc - k - 1) & 255) &&
            stored(n + 13, 36, (count - k - 1) * 2) &&
            dest(n + 16) === (k + 1 < count ? 0x3e98 : 0x3eab),
        );
        n += 17;
      }
      check(dest(n) === 0x2646);
      for (let k = count; k < 8; ++k) {
        n = find(0x725, n + 1, 8);
        check(stored(n, acc - k, 0));
      }
      n = find(0x3ead, n + 1, 13);
      const header = (start + count) & 65535;
      check(
        read(n, header) &&
          dest(n + 4) === (first ? 0x3eb4 : 0x3ebb) &&
          stored(n + 6, first ? 34 : 35, value(header)),
      );
      break;
    }
    case 0x3bee:
      check(!acc && dest(2) === (ram[67] === 2 ? 0x3bfd : 0x3bf4));
      if (ram[67] === 2) {
        check(slot(3, 0x3bff, 0x5b) && dest(3) === 0x395b);
        undo(4);
        const n = find(0x395f, 5, 21);
        check(at(n)[7] === 0x3961 + ram[77]);
      } else {
        check(dest(3) === 0x34bb);
        const n = find(0x3bf6, 4, 180);
        check(dest(n) === 0x3f7c);
      }
      break;
    default:
      throw Error("Unchecked call or return");
  }
}
