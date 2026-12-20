// An existing declaration and a new use meet at $2E8C. Statement
// numbers share a class. A FORMAT is distinguished by control bit four.
export const conflictAlgorithms = {
  0x2fc3:
    "if control_flags & $40 check the external class at $2FD7\nelse if B6 = 0 read the next declaration\nelse if reference_class = 2 and bit seven is clear append $80\nelse read the next declaration",
  0x2fd3:
    "ACC ← $80\nsend this marker to the append routine\nresume the declaration scan",
  0x3049:
    "add one, then the $28 base\nentry with zero reports 0051 for a missing formal\nfalling through from $3048 with one reports 0052",
  0x3134:
    "bias ← ACC from the diagnostic entry\nreport byte($2A + bias) through $2148\n$0B gives 0065, $0C gives 0066",
  0x3146:
    "if unresolved_tag = 0\n  if control_flags & $40 = 0 report 0052\n  advance four by two over the link\nbind the header at $3150",
  0x3159:
    "control_flags ← control_flags & $3F\nkeep the type and arity\ncontinue at $3125 to copy pointer nine into six",
  0x3161:
    "on defining FORMAT with an existing number\nif control_flags & $10 bind the record at $3165\nelse report 0065",
  0x31c4:
    "VALUE requires bit seven in the formal control\nif clear report 0054\nelse RAM[pointer_4] ← control_flags & $7F\ncontinue at $3138",
  0x31ce:
    "selector_count ← byte(selector_count + 1)\nif low(reference_class) ≠ $F report 0054\nif bit seven is clear and low(execution_mode) ≥ 3 report 0056\nelse specialize the parameter at $31DE",
  0x31de:
    "RAM[pointer_6] ← byte(high tag bits + execution_mode)\nRAM[pointer_4] ← byte(control_flags + RAM[$3C] + RAM[$3D])\nresume the workspace scan",
  0x31e6:
    "write ACC at pointer four without advancing it\nresume through $3138 with ACC zero",
  0x31ea:
    "on a format reference to an existing number\nif control_flags & $10 append the reference\nelse report 0065",
  0x31fa:
    "on an ordinary target or a DO limit\nif control_flags & $10 report 0066\nelse check the loop and the unresolved tag",
};

export function checkConflict(steps, i, ram, check, capacity) {
  const at = (n) => steps[i + n],
    to = (n) => at(n)[1],
    before = (n) => at(n)[3] & 255;
  const pc = at(0)[0],
    acc = before(0),
    flags = ram[68],
    cls = ram[39];
  const pointer = (p) => ram[102 + 2 * p] * 256 + ram[103 + 2 * p];
  const find = (site, start = 1, max = 40) => {
    for (let n = start; n <= start + max && i + n < steps.length; ++n)
      if (at(n)[0] === site) return n;
    throw Error("No $" + site.toString(16) + " after step " + (i + 1));
  };
  const write = (n, addr, b) =>
    at(n).at(-5) === (addr < capacity ? 1 : 3) &&
    at(n).at(-4) === addr &&
    at(n).at(-1) === (b & 255);
  // A conditional transfer clears ACC even on the fall-through path.
  function decision(n, taken, yes, no) {
    check(to(n) === (taken ? yes : no) && !(at(n)[4] & 255));
  }
  switch (pc) {
    case 0x2fc3: {
      check(!acc);
      decision(4, flags & 64, 0x2fd7, 0x2fc7);
      if (flags & 64) break;
      decision(6, !ram[38], 0x2f11, 0x2fca);
      if (!ram[38]) break;
      decision(9, cls !== 2, 0x2f11, 0x2fcf);
      if (cls === 2) decision(14, flags & 128, 0x2f11, 0x2fd3);
      break;
    }
    case 0x2fd3:
      check(!acc && before(1) === 128 && (at(1)[4] & 255) === 128);
      break;
    case 0x3049:
      check(before(1) === ((acc + 1) & 255) &&
        before(2) === ((acc + 0x29) & 255) && to(2) === 0x2148);
      break;
    case 0x3134:
      check(
        before(1) === ((0x2a + acc) & 255) &&
          to(1) === 0x2148 &&
          (at(1)[4] & 255) === before(1),
      );
      break;
    case 0x3146:
      check(!acc);
      decision(2, ram[40], 0x3150, 0x314a);
      if (!ram[40]) {
        decision(7, !(flags & 64), 0x3134, 0x314e);
        if (flags & 64) {
          const next = (pointer(4) + 2) & 65535;
          const end = find(0x3150, 8);
          check(write(find(0x203b, 8), 111, next));
          if ((next & 255) < 2) check(write(find(0x2042, 8), 110, next >> 8));
          check(at(end - 1)[2] === 2);
        }
      }
      break;
    case 0x3159:
      check(!acc && write(2, 68, flags & 63) && to(3) === 0x3125);
      break;
    case 0x3161:
      check(!acc);
      decision(4, !(flags & 16), 0x312c, 0x3165);
      break;
    case 0x31c4:
      check(!acc);
      decision(4, !(flags & 128), 0x3132, 0x31c8);
      if (flags & 128) check(before(8) === (flags & 127) && to(7) === 0x31e6);
      break;
    case 0x31ce:
      check(!acc && write(1, 78, ram[78] + 1));
      decision(4, (cls & 15) !== 15, 0x3132, 0x31d5);
      if ((cls & 15) !== 15) break;
      decision(9, flags & 128, 0x31de, 0x31d9);
      if (!(flags & 128)) decision(12, (ram[81] & 15) >= 3, 0x3130, 0x31de);
      break;
    case 0x31de: {
      const field = pointer(6),
        tag = (ram[70] & 240) + ram[81];
      const first = find(0x223f);
      check(!acc && write(first, field, tag));
      // The tag store precedes the three additions. Account for an alias.
      const byte = (p) => (field === p ? tag & 255 : ram[p]);
      const second = find(0x31e6, first);
      check(before(second) === ((byte(68) + byte(60) + byte(61)) & 255));
      break;
    }
    case 0x31e6: {
      const store = find(0x223f);
      check(
        write(store, pointer(4), acc) && to(find(0x31e8, store)) === 0x3138,
      );
      break;
    }
    case 0x31ea:
      check(!acc);
      decision(4, !(flags & 16), 0x312c, 0x31ee);
      break;
    case 0x31fa:
      check(!acc);
      decision(4, flags & 16, 0x312b, 0x31fe);
      break;
    default:
      throw Error("Unreviewed conflict path");
  }
}
