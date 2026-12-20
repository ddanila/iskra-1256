// RETURN is a translation action. In particular the path through the
// branch operand never reaches the statement execution interpreter.
export const returnAlgorithms = {
  0x2d94:
    "append $8A through pointer nine\nsix ← thirteen, eight ← three\nscan downwards in three-byte records at $2D9C",
  0x2d9c:
    "repeat\n  eight ← (eight − 3) mod 65536\n  tag ← RAM[eight], four ← big_endian_word(eight + 1)\nuntil tag ≠ $80 and low(tag) = 0\nif tag & $40 go to $2DAA, else append six at $2DA6",
  0x2da0:
    "digit ← low(RAM[PAGE:A4])\nACC ← byte(ACC + digit + name_tag) & $40\nif ACC ≠ 0 copy four to six again\nelse append six\nThe tag's low digit is zero. With ACC initially zero no digit can change bit six.",
  0x2da6:
    "append high(six), then low(six), through pointer nine\nresume the grammar at $2D1C",
  0x2daa:
    "six ← four via copy_pointer($46)\njump to $2DA0, the operand of the earlier length test\neight and the tag do not change",
  0x2df6:
    "append current_byte, high(thirteen), low(thirteen) through pointer three\nDO uses $40 for an open loop. The enclosing unit marker uses $00.",
};

// Predict the following operations from the state before entry. The reader
// separately checks every flag and bus transfer during replay.
export function checkReturn(steps, i, ram, check, capacity) {
  const at = (n) => steps[i + n],
    [pc, , , state] = at(0),
    acc = state & 255,
    read = (a) => (a < capacity ? ram[a] : 0),
    word = (a) => read(a) * 256 + read((a + 1) & 65535);
  function find(site, start = 0, limit = 400) {
    for (let n = start; n < start + limit && i + n < steps.length; ++n)
      if (at(n)[0] === site) return n;
    throw Error(
      "Missing RETURN operation at " + site.toString(16) + " after #" + (i + 1),
    );
  }
  function store(n, address, value) {
    const row = at(n);
    return (
      row.at(-5) === (address < capacity ? 1 : 3) &&
      row.at(-4) === address &&
      row.at(-1) === (value & 255)
    );
  }
  function append(base, values) {
    let n = 0;
    for (const [offset, b] of values.entries()) {
      n = find(0x223f, n);
      check(store(n, (base + offset) & 65535, b));
      ++n;
    }
    return n;
  }
  check(!acc);
  switch (pc) {
    case 0x2d94: {
      const n = append(word(120), [138]);
      const first = find(0x20a5, n);
      const second = find(0x20a5, first + 1);
      check(
        store(first, 114, ram[128]) &&
          store(first + 6, 115, ram[129]) &&
          store(second, 118, ram[108]) &&
          store(second + 6, 119, ram[109]) &&
          at(second + 9)[0] === 0x2d9c,
      );
      break;
    }
    case 0x2d9c: {
      let cursor = word(118),
        tag,
        n = 0;
      do {
        cursor = (cursor - 3) & 65535;
        tag = read(cursor);
        const k = find(0x2bdc, n);
        check(
          store(k, 46, tag) && at(k + 3)[1] === (tag === 128 ? 0x2bcc : 0x2be2),
        );
        n = k + 4;
      } while (tag === 128);
      check(
        store(n + 2, 27, tag & 15) &&
          at(n + 4)[0] === 0x2d9e &&
          at(n + 5)[1] === (tag & 15 ? 0x2d9c : 0x2da1),
      );
      if (!(tag & 15)) check(at(n + 8)[1] === (tag & 64 ? 0x2daa : 0x2da6));
      break;
    }
    case 0x2da0: {
      const address = ((state >> 11) << 8) | ram[28],
        digit = read(address) & 15;
      const test = (digit + ram[46]) & 64;
      check(
        at(0).at(-4) === address &&
          at(0).at(-3) === 15 &&
          (at(0)[4] & 255) === digit &&
          (at(2)[4] & 255) === test &&
          at(3)[1] === (test ? 0x2daa : 0x2da6),
      );
      break;
    }
    case 0x2da6: {
      const n = append(word(120), [ram[114], ram[115]]);
      check(at(find(0x2da8, n))[1] === 0x2d1c);
      break;
    }
    case 0x2daa: {
      const n = find(0x20a5);
      check(
        at(1)[1] === 0x20a2 &&
          (at(1)[3] & 255) === 70 &&
          store(n, 114, ram[110]) &&
          store(n + 6, 115, ram[111]) &&
          at(23)[0] === 0x2dae &&
          at(23)[1] === 0x2da0 &&
          at(27)[1] === pc &&
          at(28)[5] === at(0)[5],
      );
      break;
    }
    case 0x2df6: {
      const n = append(word(108), [ram[71], ram[128], ram[129]]);
      check(at(find(0x2dfe, n))[1] === 0x2d1c);
      break;
    }
    default:
      throw Error("Unknown RETURN path");
  }
}
