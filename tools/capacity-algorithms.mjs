// Compare the work areas before resolving control flow. Every assertion uses
// the pre-instruction RAM image or an independently predicted earlier write.
export const trainerCapacity = {
  0x20bc:
    "B0 ← ACC\nretreat pointer_0\nif pointer_3 ≥ pointer_0 report 0013 before the write\nelse RAM[pointer_0] ← B0",
  0x20ed:
    "display octal 0013 + ACC via П10\nif interpreter_state ≥ 2 report RUN and reset precision\nelse clear console_mode, set pointer_flag and poll",
  0x2100:
    "save pointer_15 in A3:A4\npointer_15 ← pointer_6\nretreat until the byte is outside $30–39, $41–5A and $60–7E\nadvance past this delimiter\nrepeat\n  emit the current byte and increment modulo 65536\nuntil pointer_15 = pointer_6\nrestore pointer_15\nAn empty spelling takes 65536 reads. Some addresses can change during printing.",
  0x215b:
    "A2 ← ACC, the offset of the low byte\nretreat pointer_0 and store RAM[A2]\nretreat pointer_0 again\nif pointer_3 ≥ pointer_0 report 0013 with one byte written\nelse decrement A2 and store RAM[A2]\nretreat wraps modulo 65536, writes beyond RAM are ignored",
  0x21eb:
    "RAM[pointer_9] ← ACC\nadvance pointer_9\nif pointer_9 < pointer_2 return\nelse set ACC to one for 0014 RECALL",
  0x2200:
    "with ACC zero compare pointer_3 to pointer_0\nif pages differ return the page subtraction\nelse return the offset subtraction\nW2 is set on equality or when pointer_3 is higher",
  0x2251:
    "RAM[pointer_3] ← ACC\nadvance pointer_3\nif pointer_3 ≥ pointer_0 report 0013 with that byte already written",
  0x262f:
    "advance pointer_14\nif its high byte is $0E report 0013\nelse write BF at pointer_2",
  0x26eb:
    "pointer_2.high ← byte(pointer_2.high + 4)\nif adding $F2 to that page carries, set pointer_2 ← $0E00\npointer_14 ← pointer_2\nmove the source backwards",
};

export const p7Capacity = {
  0xc22:
    "difference ← byte(editor_origin − A1)\nif difference = 0 read another key without echo\nelse buffer and echo the character",
  0x2a00:
    "if BD < BB call cleanup\nif BD > BB return\nif A7 < A2 call cleanup\nelse return, allowing equality",
  0x2c26:
    "if BD:A7 < BB:A2 call cleanup\nelse RAM[BD:A7] ← B5\nswitch call bank and retreat BD:A7 with borrow",
  0x2c95:
    "while A5 differs from the quote character\n  if BD:A7 < BB:A2 call cleanup\n  RAM[BD:A7] ← A5\n  retreat BD:A7 and read the next editor byte\non a quote continue at $2C43",
};

export function checkCapacity(p7, steps, i, ram, check, capacity = 65536) {
  const at = (n) => steps[i + n];
  const pc = at(0)[0],
    acc = at(0)[3] & 255;
  const dest = (n) => at(n)[1];
  const stored = (n, addr, b) =>
    at(n).at(-5) === (addr < capacity ? 1 : 3) && at(n).at(-4) === addr && at(n).at(-1) === b;
  function find(site, start, span) {
    for (let n = start; n <= start + span && i + n < steps.length; n++)
      if (at(n)[0] === site) return n;
    throw Error(
      "Missing $" +
        site.toString(16) +
        " after $" +
        pc.toString(16) +
        " at step " +
        (i + 1),
    );
  }
  if (p7) {
    const cursor = (ram[45] << 8) | ram[31],
      limit = (ram[43] << 8) | ram[26];
    check(!acc);
    if (pc === 0xc22) {
      check(dest(3) === (ram[0x53] === ram[25] ? 0xc28 : 0xc2a));
      return;
    }
    if (pc === 0x2a00) {
      check(dest(2) === (ram[45] < ram[43] ? 0x2a04 : 0x2a06));
      if (ram[45] >= ram[43])
        check(dest(6) === (ram[45] > ram[43] ? 0x2a11 : 0x2a0b));
      if (ram[45] === ram[43])
        check(dest(9) === (cursor < limit ? 0x2a0f : 0x2a11));
      return;
    }
    const quoted = pc === 0x2c95;
    if (quoted) {
      const close = ram[29] === 34;
      check(dest(2) === (close ? 0x2c43 : 0x2c9a));
      if (close) return;
    }
    if (cursor < limit) {
      const trap = ram[45] < ram[43] ? 0x2a04 : 0x2a0f;
      check(dest(find(trap, 1, 16)) === 0x21d8);
      return;
    }
    const write = find(quoted ? 0x2c9f : 0x2c2b, 1, 24);
    check(stored(write, cursor, ram[quoted ? 29 : 37]));
    check(
      dest(write + 2) === 0xbc2 && stored(write + 5, 31, (cursor - 1) & 255),
    );
    if (!ram[31]) check(stored(write + 8, 45, (ram[45] - 1) & 255));
    return;
  }
  const pointer = (n) => (ram[0x66 + 2 * n] << 8) | ram[0x67 + 2 * n];
  const stack = pointer(0),
    arena = pointer(3);
  switch (pc) {
    case 0x20bc: {
      const top = (stack - 1) & 65535;
      const n = find(0x20c1, 1, 44);
      check(stored(0, 32, acc) && stored(find(0x205c, 1, n), 0x67, top & 255));
      check(dest(n) === (arena >= top ? 0x20c8 : 0x20c3));
      if (arena < top) check(stored(find(0x223f, n, 28), top, acc));
      break;
    }
    case 0x20ed: {
      const state = ram[0x31];
      check((at(2)[3] & 255) === ((11 + acc) & 255) && dest(2) === 0xd89);
      const n = find(0x20f5, 3, 20000);
      check(dest(n) === (state >= 2 ? 0x20fe : 0x20f7));
      if (state >= 2)
        check(dest(n + 1) === 0x28d9 && (at(n + 4)[3] & 255) === 3);
      else
        check(
          stored(n + 1, 0x60, 0) &&
            stored(n + 3, 0x5e, 1) &&
            dest(n + 6) === 0xf10,
        );
      break;
    }
    case 0x2100: {
      const end = pointer(6),
        saved = pointer(15);
      check(!acc && stored(1, 27, saved >> 8) && stored(3, 28, saved & 255));
      let next = 4,
        cursor = end;
      while (true) {
        cursor = (cursor - 1) & 65535;
        const ch = ram[cursor];
        const letterOrDigit =
          (ch >= 48 && ch <= 57) ||
          (ch >= 65 && ch <= 90) ||
          (ch >= 96 && ch <= 126);
        const read = find(0x2133, next, 88);
        check(at(read).at(-4) === cursor && at(read).at(-1) === ch);
        const branch = find(0x2114, read, 42);
        check(dest(branch) === (letterOrDigit ? 0x210a : 0x2116));
        next = branch + 1;
        if (!letterOrDigit) break;
      }
      cursor = (cursor + 1) & 65535;
      // On an empty spelling the backward search already stopped at
      // end - 1. The forward loop tests after emitting. In a full lap
      // it reads its own moving cursor, A registers and display counters.
      // Replay validates the writes separately. Apply only earlier ones.
      const live = cursor === end ? ram.slice(0, capacity) : null;
      let updated = 0;
      do {
        const read = find(0x2133, next, 68);
        if (live) {
          while (updated < read) {
            const r = at(updated++);
            for (let k = r[2] < 3 ? 7 : r[2] < 5 ? 9 : 10; k < r.length; k += 5)
              if (r[k] === 1) live[r[k + 1]] = r[k + 4];
          }
        }
        const byte = cursor < capacity ? (live || ram)[cursor] : 0;
        check(at(read).at(-5) === (cursor < capacity ? 0 : 2) &&
          at(read).at(-4) === cursor && at(read).at(-1) === byte);
        const output = find(0x211e, next, 68);
        check((at(output)[3] & 255) === byte);
        cursor = (cursor + 1) & 65535;
        const branch = find(0x2122, output, 3000);
        check(dest(branch) === (cursor === end ? 0x2124 : 0x211a));
        next = branch + 1;
      } while (cursor !== end);
      check(
        stored(next + 2, 0x84, saved >> 8) &&
          stored(next + 4, 0x85, saved & 255),
      );
      break;
    }
    case 0x215b: {
      const top = (stack - 2) & 65535;
      const first = find(0x223f, 1, 42);
      check(stored(0, 26, acc) && stored(first, (stack - 1) & 65535, ram[acc]));
      const branch = find(0x2168, first, 44);
      check(stored(find(0x205c, first, 26), 0x67, top & 255));
      check(dest(branch) === (arena >= top ? 0x2173 : 0x216a));
      if (arena < top)
        check(stored(find(0x223f, branch, 32), top, ram[(acc - 1) & 255]));
      break;
    }
    case 0x21eb: {
      const out = pointer(9),
        next = (out + 1) & 65535,
        input = pointer(2);
      const write = find(0x223f, 1, 30);
      const test = find(0x21f8, write, 68);
      check(stored(write, out, acc));
      // Unequal pages use the low-nibble carry of input.high − next.high.
      const less =
        next >> 8 === input >> 8
          ? next < input
          : ((input >> 8) & 15) >= ((next >> 8) & 15);
      check(dest(test) === (less ? 0x21fd : 0x21fa));
      if (!less)
        check((at(test + 2)[3] & 255) === 1 && dest(test + 2) === 0x20ed);
      break;
    }
    case 0x2200: {
      const equal = arena >> 8 === stack >> 8;
      check(!acc && dest(5) === (equal ? 0x220e : 0x220a));
      const exit = at(equal ? 10 : 8);
      const delta = equal ? arena - stack : (arena >> 8) - (stack >> 8);
      check(
        (exit[3] & 255) === (delta & 255) &&
          !!(exit[3] & 512) === arena >= stack,
      );
      break;
    }
    case 0x2251: {
      const end = (arena + 1) & 65535;
      const write = find(0x223f, 1, 30);
      check(stored(write, arena, acc));
      check(dest(find(0x225a, write, 50)) === (end >= stack ? 0x225d : 0x225c));
      break;
    }
    case 0x262f: {
      const end = (pointer(14) + 1) & 65535;
      const n = find(0x2637, 1, 32);
      check(dest(n) === (end >> 8 === 14 ? 0x2639 : 0x263b));
      if (end >> 8 !== 14)
        check(stored(find(0x223f, n, 34), pointer(2), ram[47]));
      break;
    }
    case 0x26eb: {
      const proposed = (pointer(2) + 1024) & 65535;
      const end = Math.min(proposed, 0xe00);
      check(
        !acc &&
          stored(1, 0x6a, proposed >> 8) &&
          dest(4) === (proposed >= 0xe00 ? 0x26f6 : 0x26f4),
      );
      if (proposed >= 0xe00) check(stored(6, 0x6a, 14) && stored(7, 0x6b, 0));
      const hi = find(0x20a5, 5, 50);
      check(
        stored(hi, 0x82, end >> 8) &&
          stored(find(0x20ab, hi, 12), 0x83, end & 255),
      );
      break;
    }
  }
}
