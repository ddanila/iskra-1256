// In the trainer the same subtraction supplies both a signed loop test
// and, on overflow, an index into the second diagnostic row.
export const boundAlgorithms = {
  0x3270:
    "initial ← RAM[$42] ≠ 0\nif not initial, add the step and store the candidate\nRAM[$42] ← saved step sign from $30",
  0x3291:
    "equal ← (B2 = $40 and pair[7] = 0)\nsameSign ← ((B2 XOR saved_step_sign) & $80) = 0\nRAM[$42] ← 1 if equal or sameSign else 0\nreturn through $329F, even after 0114",
  0x32f4:
    "ACC ← byte(ACC + $30) via three additions\nrequest multiplication at $0847, then merge the operand types",
  0x32f6:
    "ACC ← byte(ACC + $20) via two additions\nrequest first minus second at $0847, then merge the operand types",
  0x32f8:
    "ACC ← byte(ACC + $10)\ncall $0847 in П10 and merge types at $33DA\nA−X negates X before entering here with ACC zero",
  0x0847:
    "A0 ← ACC, page ← 0\nif A0 ≤ 14, call $005F with low(A0)\nelse A3 ← (A0 & $F0) + 4 and dispatch by high(A0)\n$0F divides, $10 adds, $20 subtracts, $30 multiplies\n$40 to $60 compare",
  0x02f2:
    "with ACC = 0, subtract A3.low\nif zero, use the function saved at RAM[$35] and return through $02F7\nelse use A3.high and return through $02FA",
  0x004e:
    "slot ← $47 + A3.high\nreport ROM[slot] in octal via $0059\n$48 and $49 both give 0114",
  0x0053:
    "slot ← $38 + low(RAM[$35])\nreport ROM[slot] in octal via $0059\nignore the saved sign",
  0x0059:
    "ACC ← ROM[page $00, offset ACC]\ncall $214D across banks to display the diagnostic\nreturn to the row selector’s caller",
};

export function acceptBound(header, leading, sign) {
  return Number((header === 0x40 && !leading) || !((header ^ sign) & 128));
}

export function checkDiagnosticRows(rom, audit) {
  // Index 14 is general power. Division and the three direct arithmetic
  // operations use a separate base immediately following that column.
  const rows = [
    0x55, 0x56, 0x38, 0x54, 0x54, 0x54, 0x50, 0x52, 0x38, 0x38,
    0x53, 0x51, 0x38, 0x38, 0x4e, 0x4d, 0x4c, 0x4c, 0x4f,
  ];
  rows.forEach((value, i) => {
    const slot = 0x38 + i;
    const required = [0, 1, 3, 4, 6, 7, 11, 14, 15, 16, 17, 18].includes(i);
    if (rom[slot] !== value || (required && !audit.readers[slot]?.includes(0x59)))
      throw Error("Arithmetic diagnostic at $" + slot.toString(16));
  });
}

export function checkBounds(steps, i, ram, check, rom) {
  const at = (n) => steps[i + n],
    [pc, , , state] = at(0),
    acc = state & 255,
    store = (n, address, value) =>
      at(n).at(-5) === 1 && at(n).at(-4) === address && at(n).at(-1) === value;
  function find(site, limit) {
    for (let n = 0; n < limit && i + n < steps.length; ++n)
      if (at(n)[0] === site) return n;
    throw Error("Missing $" + site.toString(16) + " after #" + (i + 1));
  }
  switch (pc) {
    case 0x3270: {
      const initial = ram[0x42] !== 0;
      check(!acc && at(2)[1] === (initial ? 0x328a : 0x3275));
      const n = find(0x328a, 50000);
      if (!initial) check(find(0x3277, n) > 3);
      check(at(n).at(-4) === 0x30 && store(n + 1, 0x42, ram[0x30]));
      break;
    }
    case 0x3291: {
      const sign = ram[0x42], header = ram[34], leading = ram[7];
      const equal = header === 0x40 && !leading;
      const n = find(0x3293, 14);
      check(!acc && !(sign & 127) && at(n)[1] === (equal ? 0x329c : 0x3295));
      const end = find(0x329d, 20);
      check(store(end, 0x42, acceptBound(header, leading, sign)) &&
            at(end + 1)[0] === 0x329f);
      break;
    }
    case 0x32f4:
    case 0x32f6:
    case 0x32f8: {
      const additions = (0x32fa - pc) / 2;
      const call = at(additions + 1);
      check(call[0] === 0x32fb && call[1] === 0x847 &&
            (call[3] & 255) === ((acc + 16 * additions) & 255));
      break;
    }
    case 0x847: {
      const n = find(0x84d, 64);
      check(store(0, 24, acc) && !(at(n)[3] >> 11) &&
            at(n)[1] === (acc <= 14 ? 0x85d : 0x84f));
      if (acc <= 14) {
        check((at(n + 2)[3] & 255) === acc && at(n + 2)[1] === 0x5f);
      } else {
        const mode = acc >> 4;
        check(store(n + 4, 27, (mode << 4) + 4) &&
              at(n + 6)[7] === 0x856 + mode);
      }
      break;
    }
    case 0x2f2: {
      const direct = ram[27] & 15;
      check(!acc && at(1)[1] === (direct ? 0x2f8 : 0x2f5) &&
            at(2)[1] === (direct ? 0x4e : 0x53));
      break;
    }
    case 0x4e:
    case 0x53: {
      const slot = pc === 0x4e ? 0x47 + (ram[27] >> 4) : 0x38 + (ram[0x35] & 15);
      check(!acc && at(3)[0] === 0x59 &&
            at(3)[7] === slot && at(3)[8] === rom[slot]);
      break;
    }
    case 0x59:
      check(at(0)[7] === acc && at(0)[8] === rom[acc] &&
            (at(2)[3] & 255) === rom[acc] && at(2)[1] === 0x214d);
      break;
  }
}
