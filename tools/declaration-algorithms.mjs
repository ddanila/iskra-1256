// Check the values present on entry, including both stacks on a return.
export const declarationAlgorithms = {
  0x2549:
    "digit ← BF − $30, with BF in $30…$39\nx ← decimal_prefix\nif x ≥ 22 fail without changing the prefix\nA0 ← 2x\ndecimal_prefix ← 5 × A0 + digit\nW2 is clear because the largest sum is 219\nresume at $250F",
  0x3800:
    "if A4 ≠ 2 dispatch the tagged selector at $380E\nelse initializer_repetitions ← RAM[pointer_2]\nadvance pointer_2\npush $17 and resume evaluation",
  0x3c73:
    "repeat\n  if size.low12 = 0 report 0101 via $33C9\n  else store a Boolean byte or a number at pointer_7\n  initializer_repetitions ← byte(initializer_repetitions − 1)\n  if zero discard one stack byte and compare priorities\n  else advance one numeric record even for a Boolean and decrement size",
  0x3fc0:
    "stride ← 4 for six digits, 7 for twelve\npointer_7 ← word(pointer_7 + stride)\nsize ← word(size − 1)\nreturn with carry from the decrement",
  0x3a5b:
    "save pointer_2 in pointer_5\nretreat the stack one byte\nfind the declaration via $2A92\npointer_2 ← pointer_4\nevaluation_flag ← 1\nsupply $3C to $3A29",
  0x3a00:
    "pop mode, pointer_2, selector, pointer_3 and expression_flag_a\nretreat the restored pointer_2 once\npop control_flags and pointer_7 backwards from pointer_3\nif selector = 8 finish the statement function at $3A2E\nelse reload the value only for selector 4 and join $3A23",
  0x3a2e:
    "apply pending conversion via $3F91\nevaluation_flag ← 1\nexpression_flag_b ← 0 from cleared ACC\nsupply $3E to $3A29",
};

export function checkDeclaration(steps, i, ram, check) {
  const at = (n) => steps[i + n];
  const pc = at(0)[0];
  const dest = (n) => at(n)[1];
  const stored = (n, addr, value) =>
    at(n).at(-5) === 1 && at(n).at(-4) === addr && at(n).at(-1) === value;
  const pair = (addr) => (ram[addr] << 8) | ram[(addr + 1) & 65535];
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
  check(!(at(0)[3] & 255));
  switch (pc) {
    case 0x2549: {
      const d = ram[47] - 48,
        x = ram[0x43];
      check(d >= 0 && d <= 9 && stored(2, 32, d) && stored(4, 24, x));
      check(dest(7) === (x >= 22 ? 0x25df : 0x2555));
      if (x < 22) {
        check(stored(10, 24, 2 * x) && stored(17, 0x43, 10 * x + d));
        check(!(at(18)[3] & 512) && dest(18) === 0x2562 && dest(19) === 0x250f);
      }
      break;
    }
    case 0x3800: {
      const repeat = ram[28] === 2;
      check(dest(2) === (repeat ? 0x3805 : 0x380e));
      if (repeat) {
        const src = pair(0x6a);
        const n = find(0x34d4, 3, 40);
        check(
          stored(n, 0x48, ram[src]) && stored(n + 3, 0x6b, (src + 1) & 255),
        );
        const push = find(0x3809, n, 20);
        check(dest(push) === 0x20bc && (at(push)[3] & 255) === 0x17);
      }
      break;
    }
    case 0x3c73: {
      const count = ram[0x48],
        room = pair(0x7e) & 4095;
      const n = find(0x3c75, 1, 10000);
      check(
        count > 0 &&
          dest(0) === 0x33c9 &&
          at(n - 1)[0] === (room ? 0x33d9 : 0x33d6),
      );
      const writes = [];
      for (let j = 1; j < n; j++)
        if ([0x3e55, 0x3e83].includes(at(j)[0])) writes.push(j);
      if (ram[0x44] & 32) {
        check(!writes.length);
        if (room) {
          const value = find(0x3f80, 1, n);
          const store = find(0x223f, value, n - value);
          check(store < n && stored(store, pair(0x74), ram[0x42]));
        }
      } else {
        // Check the entire real record against the number before $33C9.
        check(ram[0x44] & 16);
        const pairs = ram[0x5b] / 2;
        check(writes.length === (room ? pairs + 1 : 0));
        for (const [k, j] of writes.entries())
          check(
            stored(
              j,
              (pair(0x74) + k) & 65535,
              k === pairs ? ram[34] : ram[7 - k],
            ),
          );
      }
      check(stored(n + 1, 0x48, count - 1));
      check(dest(n + 4) === (count === 1 ? 0x3c7d : 0x3c81));
      if (count === 1) {
        check(
          dest(n + 5) === 0x2025 && dest(find(0x3c7f, n + 6, 25)) === 0x3c02,
        );
      } else
        check(
          dest(n + 5) === 0x3fc0 && dest(find(0x3c83, n + 6, 65)) === 0x3c73,
        );
      break;
    }
    case 0x3fc0: {
      const end = (pair(0x74) + (ram[0x5b] === 6 ? 4 : 7)) & 65535,
        left = (pair(0x7e) - 1) & 65535;
      const n = find(0x3fc4, 1, 64);
      const result = new Map();
      for (let j = 1; j < n; j++)
        if (at(j).at(-5) === 1 && at(j).length >= 12)
          result.set(at(j).at(-4), at(j).at(-1));
      for (const [a, x] of [
        [0x74, end >> 8],
        [0x75, end & 255],
        [0x7e, left >> 8],
        [0x7f, left & 255],
      ])
        check((result.get(a) ?? ram[a]) === x);
      check(result.has(0x75) && result.has(0x7f));
      break;
    }
    case 0x3a5b: {
      const p = pair(0x6a),
        save = find(0x20a5, 1, 24);
      check(
        stored(save, 0x70, p >> 8) &&
          stored(find(0x20ab, save, 8), 0x71, p & 255),
      );
      const search = find(0x3a61, save, 32);
      check(
        stored(find(0x205c, save, 22), 0x67, (ram[0x67] - 1) & 255) &&
          dest(search) === 0x2a92,
      );
      const copy = find(0x3a63, search, 50000);
      let body = pair(0x6e);
      for (let j = search; j < copy; j++) {
        const s = at(j);
        if (s.length < 12 || s.at(-5) !== 1) continue;
        if (s.at(-4) === 0x6e) body = (body & 255) | (s.at(-1) << 8);
        if (s.at(-4) === 0x6f) body = (body & 0xff00) | s.at(-1);
      }
      const hi = find(0x20a5, copy, 24),
        flag = find(0x3a66, hi, 16);
      check(
        stored(hi, 0x6a, body >> 8) &&
          stored(find(0x20ab, hi, 10), 0x6b, body & 255),
      );
      check(
        stored(flag, 0x33, 1) &&
          dest(flag + 2) === 0x3a29 &&
          (at(flag + 3)[3] & 255) === 0x3c,
      );
      break;
    }
    case 0x3a00: {
      const frame = pair(0x66),
        sp = pair(frame + 4),
        selector = ram[frame + 3];
      const out = find(0x3a1a, 1, 460);
      const expected = [
        [0x3a02, 0x38, ram[frame]],
        [0x217a, 0x6a, ram[frame + 1]],
        [0x2183, 0x6b, ram[frame + 2]],
        [0x205c, 0x6b, (ram[frame + 2] - 1) & 255],
        [0x3a0c, 29, selector],
        [0x217a, 0x6c, sp >> 8],
        [0x2183, 0x6d, sp & 255],
        [0x3a13, 0x3a, ram[frame + 6]],
        [0x21c5, 0x44, ram[(sp - 1) & 65535]],
        [0x221c, 0x75, ram[(sp - 2) & 65535]],
        [0x2225, 0x74, ram[(sp - 3) & 65535]],
      ];
      let n = 1;
      for (const [site, addr, value] of expected) {
        n = find(site, n, out - n);
        check(stored(n, addr, value));
        n++;
      }
      check(dest(out) === (selector === 8 ? 0x3a2e : 0x3a1c));
      if (selector !== 8)
        check(dest(out + 3) === (selector === 4 ? 0x3a21 : 0x3a23));
      break;
    }
    case 0x3a2e: {
      check(
        dest(0) === 0x3f91 && dest(5) === (ram[0x44] & 16 ? 0x3fa9 : 0x3f95),
      );
      const flag = find(0x3a31, 6, 3000);
      check(
        stored(flag, 0x33, 1) &&
          dest(flag + 1) === 0x3a25 &&
          stored(flag + 2, 0x3b, 0),
      );
      check(at(flag + 4)[0] === 0x3a29 && (at(flag + 4)[3] & 255) === 0x3e);
      break;
    }
  }
}
