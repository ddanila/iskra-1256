// An optional parameter delimiter patches the translated text. Pointer four
// can still refer to that patch when the formal scan resumes.
export const parameterAlgorithms = {
  0x2a57:
    "B0 ← name_tag OR $40\nRAM[pointer_8] ← B0\nreturn without changing the saved register",
  0x2ec5:
    "A6 ← execution_mode\nif low(current_byte) = low(A6) resume the scan\nelse if workspace_mode ≠ 0 set the trial flag\nelse if low(A6) ≠ $F report the cursor\nelse replace the class with current_byte",
  0x3051:
    "if name_tag & $10 set B2 and translation_flag to $10\nsearch earlier names at $305C\nif no match try the preceding scope at $3026",
  0x306a:
    "mark the saved tag with $40 through pointer eight\nname_tag ← name_tag OR $C0\nappend an expression record and link the resolved name",
  0x1f9a:
    "pointer_4 ← word(pointer_4 + 3)\nswitch back to П9 through $1FA1\nscan for a declaration tag at $2D29",
  0x2ab2:
    "pointer_4 ← pop_word()\nif zero return\ncopy the address to pointer six and read tag and control\nB7 ← low(tag)\nif bit seven is clear test the actual at $2ADD\nelse require a name or the B6 exception",
  0x2add:
    "if named_actual = 0 test only bit five\nelse if actual_class ≠ 4 or low(argument_count) = 1 check both class and bit five\nelse test only bit five",
  0x2c2c:
    "pointer_10 ← pointer_9\ncontinue at patch_forward_address\non return to the grammar pointer four still points at the high byte",
  0x2c30:
    "pointer_4 ← pop_word() (high byte first)\nRAM[pointer_4] ← low byte of pointer ten\npointer_4 ← word(pointer_4 + 1)\nRAM[pointer_4] ← high byte of pointer ten\nresume through $2C16",
  0x2ee0:
    "arg ← current_byte\nA6 ← arg, A5 ← $38 + low(arg)\nread the high digit at A5 on page zero\nif it matches high(arg) resume at $2E7C\nelse if workspace_mode ≠ 0 set workspace_flag to 1\nelse report the grammar position at $2EF5",
  0x3b98:
    "if the formal has bit seven clear evaluate or copy the actual at $3BC1\nelse if named_actual ≠ 0 push the address in pointer five\nelse build a tag and control around the temporary value before pushing its address",
};
export function checkParameter(steps, i, ram, check, capacity) {
  const at = (n) => steps[i + n],
    to = (n) => at(n)[1],
    pc = at(0)[0];
  const find = (site, start = 1, max = 120) => {
    for (let n = start; n <= start + max && i + n < steps.length; n++)
      if (at(n)[0] === site) return n;
    throw Error("No $" + site.toString(16) + " after step " + (i + 1));
  };
  const write = (n, addr, b) =>
    at(n).at(-5) === (addr < capacity ? 1 : 3) &&
    at(n).at(-4) === addr &&
    at(n).at(-1) === (b & 255);
  const word = (p) => ram[p] * 256 + ram[(p + 1) & 65535];
  const pointer = (p) => word(102 + p * 2);
  const pop = () => {
    const addr = word(pointer(0));
    const high = find(0x217a),
      low = find(0x2183, high);
    check(write(high, 110, addr >> 8) && write(low, 111, addr));
    return [addr, low];
  };
  check(!(at(0)[3] & 255));
  switch (pc) {
    case 0x2a57:
    case 0x306a: {
      const tag = ram[46],
        mark = tag | 64;
      const start = pc === 0x306a ? 1 : 0;
      check(write(start + 3, 32, mark));
      const store = find(0x223f, start + 4);
      check(write(store, pointer(8), mark));
      if (start) {
        const append = find(0x3070, store);
        check(write(append - 1, 46, tag | 192));
      }
      break;
    }
    case 0x3051:
      check(to(2) === (ram[46] & 16 ? 0x3056 : 0x305c));
      if (ram[46] & 16) check(write(4, 34, 16) && write(6, 63, 16));
      check(to(ram[46] & 16 ? 7 : 3) === 0x2b46);
      break;
    case 0x2ec5: {
      const mode = ram[81],
        arg = ram[71],
        equal = !((mode ^ arg) & 15);
      check(write(1, 30, mode) && to(5) === (equal ? 0x2e7c : 0x2ece));
      if (equal) break;
      check(to(8) === (ram[53] ? 0x2ef9 : 0x2ed3));
      if (ram[53]) check(write(10, 54, 1));
      else {
        const empty = (mode & 15) === 15;
        check(to(11) === (empty ? 0x2ed8 : 0x2ef5));
        if (empty) check(write(13, 81, arg));
      }
      break;
    }
    case 0x1f9a: {
      const p = (pointer(4) + 3) & 65535;
      check(write(find(0x203b), 111, p));
      if ((p & 255) < 3) check(write(find(0x2042), 110, p >> 8));
      const end = find(0x1f9f);
      check(
        at(end)[7] === 0x1fa1 && to(end) === 0x2d29 && to(end + 1) === 0x2a92,
      );
      break;
    }
    case 0x2ab2: {
      const [addr, low] = pop();
      const test = find(0x2ab8, low);
      check(to(test) === (addr ? 0x2aba : 0x2adc));
      if (!addr) break;
      const tag = ram[addr],
        flags = ram[(addr + 1) & 65535];
      const store = find(0x2a68, test);
      const control = find(0x2a6e, store);
      check(
        write(store, 70, tag) &&
          write(control, 68, flags) &&
          write(control + 3, 39, tag & 15),
      );
      check(to(find(0x2abe, control)) === (flags & 128 ? 0x2ac0 : 0x2add));
      break;
    }
    case 0x2add:
      check(to(2) === (ram[58] ? 0x2ae3 : 0x2aee));
      if (ram[58]) {
        check(to(5) === (ram[81] === 4 ? 0x2ae9 : 0x2ada));
        if (ram[81] === 4)
          check(to(8) === ((ram[78] & 15) === 1 ? 0x2ada : 0x2aee));
      }
      break;
    case 0x2c2c: {
      const p = pointer(9);
      check(write(find(0x20a5), 122, p >> 8) && write(find(0x20ab), 123, p));
      check(at(find(0x2c30) - 1)[2] === 2);
      break;
    }
    case 0x2c30: {
      const [addr, low] = pop();
      const first = find(0x223f, low),
        second = find(0x223f, first + 1);
      check(
        write(first, addr, ram[123]) &&
          write(find(0x2017, first), 111, addr + 1),
      );
      check(
        write(second, (addr + 1) & 65535, addr === 122 ? ram[123] : ram[122]),
      );
      check(to(find(0x2c3c, second)) === 0x2c16);
      break;
    }
    case 0x2ee0: {
      const arg = ram[71],
        slot = 56 + (arg & 15),
        value = ram[slot] >> 4;
      check(
        write(1, 30, arg) &&
          write(5, 29, slot) &&
          at(7).at(-4) === slot &&
          (at(7)[4] & 255) === value,
      );
      const same = value === arg >> 4;
      check(to(10) === (same ? 0x2e7c : 0x2ef0));
      if (!same) {
        check(to(13) === (ram[53] ? 0x2ef9 : 0x2ef5));
        if (ram[53]) check(write(15, 54, 1));
      }
      break;
    }
    case 0x3b98:
      check(to(4) === (ram[68] & 128 ? 0x3b9c : 0x3bc1));
      if (ram[68] & 128) check(to(7) === (ram[58] ? 0x3bb3 : 0x3ba1));
      break;
    default:
      throw Error("Unreviewed parameter path");
  }
}
