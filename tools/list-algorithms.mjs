// Compare the allocation and the two independent element calculations.
// The Boolean case really does use different widths here.
export const listAlgorithms = {
  0x32bd:
    "if control_flags & $20 load RAM[pointer_7] into boolean_value\nelse load the first group and test the leading digit pair\nif the tested byte is $FF report 0102 with a cleared result\nunpack the expression flags and return",
  0x32e7:
    "stride ← 4 when precision_digits = 6, otherwise 7\nadvance pointer seven by stride even with a Boolean control\nreturn via $32F3",
  0x3305:
    "if control_flags & $20 append A4 through pointer three and return\nelse copy the first numeric group and its header\n$3300 supplies an initial $FF for an unassigned element",
  0x3c00:
    "check the remaining count at $33C9\nstore the current value or report 0101\nreturn to precedence through the slot at $3C04",
  0x3d3b:
    "if low12(items_left) = 0 restore console_mode and leave the field\nelse advance pointer seven, decrement the count and read another field",
  0x3d49:
    "runtime_mode ← ACC\ninterpreter_state ← 2\nif execution_code = $96 fetch another selector\notherwise compare operator priorities, including $97 at the index control",
  0x3d72:
    "if execution_code ≠ $A1 finish this field at $3D49\nelse mark the end of the output list and advance the format",
  0x3f65:
    "use stride 4 if bit six is clear and precision_digits = 6, otherwise 7\npointer_7 ← word(pointer_7 + stride × size)\nclear both bytes of size and dispatch through $3F7B\nbit five does not change this calculation",
};
export function checkList(steps, i, ram, check, capacity) {
  const at = (n) => steps[i + n],
    to = (n) => at(n)[1],
    pc = at(0)[0],
    acc = at(0)[3] & 255;
  const find = (site, start = 1, max = 160) => {
    for (let n = start; n <= start + max && i + n < steps.length; n++)
      if (at(n)[0] === site) return n;
    throw Error("No $" + site.toString(16) + " after step " + (i + 1));
  };
  const write = (n, addr, b) =>
    at(n).at(-5) === (addr < capacity ? 1 : 3) &&
    at(n).at(-4) === addr &&
    at(n).at(-1) === (b & 255);
  const word = (p) => ram[p] * 256 + ram[p + 1];
  const base = word(116),
    flags = ram[68],
    short = ram[91] === 6;
  switch (pc) {
    case 0x32bd: {
      const logical = flags & 32;
      check(!acc && to(4) === (logical ? 0x32c1 : 0x32d1));
      const b = base < capacity ? ram[base] : 0;
      if (logical) {
        const value = find(0x32c5, 5, 45);
        check(
          write(value, 66, b) &&
            to(value + 3) === (b === 255 ? 0x32cd : 0x32de),
        );
        if (b === 255)
          check(write(value + 4, 66, 0) && to(value + 5) === 0x32db);
      } else {
        const first = find(0x3e9a, 5, 60);
        check(at(first).at(-4) === base && at(first).at(-1) === b);
        check(to(find(0x32d9, first, 240)) === (b === 255 ? 0x32db : 0x32de));
      }
      break;
    }
    case 0x32e7: {
      const addr = (base + (short ? 4 : 7)) & 65535;
      check(!acc && to(2) === (short ? 0x32ee : 0x32ed));
      check(write(find(0x203b), 117, addr));
      if ((addr & 255) < (short ? 4 : 7))
        check(write(find(0x2042), 116, addr >> 8));
      break;
    }
    case 0x3305: {
      check(!acc && to(4) === (flags & 32 ? 0x330c : 0x3309));
      if (flags & 32) {
        const n = find(0x223f);
        check(write(n, word(108), ram[28]) && at(find(0x330f, n))[2] === 2);
      } else check(to(5) === 0x3ebe);
      break;
    }
    case 0x3c00: {
      check(!acc && to(0) === 0x33c9);
      const free = word(126) & 4095;
      const call = find(0x3c02, 1, 16000);
      check(
        at(call - 1)[0] === (free ? 0x33d9 : 0x33d6) && at(call)[7] === 0x3c04,
      );
      break;
    }
    case 0x3d3b: {
      const more = word(126) & 4095;
      check(!acc && to(find(0x3d3f)) === (more ? 0x3d41 : 0x3d45));
      break;
    }
    case 0x3d49:
      check(
        write(0, 92, acc) &&
          write(2, 49, 2) &&
          to(5) === (ram[64] === 0x96 ? 0x3d07 : 0x3d54),
      );
      break;
    case 0x3d72:
      check(!acc && to(2) === (ram[64] === 0xa1 ? 0x3d78 : 0x3d49));
      if (ram[64] === 0xa1) check(write(4, 59, 1));
      break;
    case 0x3f65: {
      const four = !(flags & 64) && short;
      const address = (base + (four ? 4 : 7) * word(126)) & 65535;
      check(!acc && to(4) === (flags & 64 ? 0x3f73 : 0x3f69));
      if (!(flags & 64)) check(to(7) === (short ? 0x3f6f : 0x3f73));
      const n = find(four ? 0x3e49 : 0x3e28, 4, 220);
      check(write(n, 116, address >> 8) && write(n + 2, 117, address));
      const clear = find(0x3f75, n, 8);
      check(
        write(clear, 126, 0) &&
          write(clear + 1, 127, 0) &&
          at(clear + 2)[7] === 0x3f7b,
      );
      break;
    }
    default:
      throw Error("Unreviewed list path");
  }
}
