// Independent checks on the two unusual product continuations, plus the
// column reader and selector used when a product re-enters evaluation.
export const fractionAlgorithms = {
  0x01f3:
    "A2 ← ROM[$0100 + byte(B5 + 3)]\ntoggle bit 4 of A4\nif A4.high is now zero increment B5 and return A2.low\nelse return A2.high, even when A4.high changed from nine to eight",
  0x05e5:
    "store ROM[$0500 + A1] at PAGE:A0\nif low(A0) + low(B4) < 16 leave via $05EC\nelse decrement A0, add stride A2 to A1 modulo 256 and repeat\nthe lookup has no separate upper bound on the column",
  0x0666:
    "A1 ← byte(B2 + $C0) & $C0\nif A1 = 0 report a scale error via $067F\nelse if A1 ≥ $80 adjust the scale via $067C\nelse clear an underflow via $0672",
  0x07d7:
    "index ← low(A3)\nPC ← $0700 + ROM[$07DA + index]\nclear ACC\nindex twelve reads a page operand, fourteen reads a DISPATCH opcode",
  0x0730:
    "replace A1.high with low(ACC), then toggle bit 3\nwhile B3 ≠ 0 decrement B3 and add the selected packed digits\ndecrement once more, leaving B3 = $FF\nfrom $07D8 add group $08 to group $00 255 times modulo 10^16",
  0x0702:
    "add eleven to the high digit at PAGE:A0\nif there is a digit carry propagate rounding into the next pair\notherwise clear from A0 down to the group boundary\nfrom $07D8 start at $FF instead of loading B1",
};

function digits(ram, end) {
  let x = 0n;
  for (let n = end; n > end - 8; --n) {
    const value = ram[n],
      hi = value >> 4,
      lo = value & 15;
    if (hi > 9 || lo > 9)
      throw Error("Nondecimal group at the alternate addition");
    x = x * 100n + BigInt(10 * hi + lo);
  }
  return x;
}

export function checkFraction(steps, i, ram, check) {
  const at = (n) => steps[i + n],
    row = at(0),
    pc = row[0],
    acc = row[3] & 255;
  if (pc === 0x1f3) {
    const index = (acc + ram[37] + 3) & 255;
    check(
      at(2)[7] === 0x100 + index &&
        at(3).at(-1) === at(2)[8] &&
        at(4)[1] === 0x930,
    );
    const high = ram[28] >> 4 !== 1;
    check(at(7).at(-1) === (ram[28] ^ 16));
    if (!high)
      check(at(10).at(-4) === 37 && at(10).at(-1) === ((ram[37] + 1) & 255));
    check(
      (at(high ? 9 : 11)[4] & 255) === (high ? at(2)[8] >> 4 : at(2)[8] & 15),
    );
  } else if (pc === 0x5e5) {
    const index = (acc + ram[25]) & 255;
    check(
      at(1)[7] === 0x500 + index &&
        at(2).at(-4) === (row[3] >> 11) * 256 + ram[24] &&
        at(2).at(-1) === at(1)[8],
    );
    const again = (ram[24] & 15) + (ram[36] & 15) >= 16;
    check(at(5)[1] === (again ? 0x5f5 : 0x5ec));
    if (again)
      check(
        at(8).at(-1) === ((ram[24] - 1) & 255) &&
          at(11).at(-1) === ((ram[26] + ram[25]) & 255) &&
          at(12)[1] === pc,
      );
  } else if (pc === 0x666) {
    const top = (ram[34] + 192) & 192;
    check(!acc && at(3).at(-1) === top && at(4)[1] === (top ? 0x66e : 0x67f));
    if (top) check(at(7)[1] === (top >= 128 ? 0x67c : 0x672));
  } else if (pc === 0x7d7) {
    const n = ram[27] & 15,
      target = [
        0xe2,
        0xe8,
        0xe5,
        null,
        0xf1,
        0xf1,
        0xeb,
        0xeb,
        null,
        null,
        null,
        null,
        2,
        null,
        0x30,
      ][n];
    check(
      !acc &&
        target != null &&
        at(1)[7] === 0x7da + n &&
        at(1)[8] === target &&
        at(1)[1] === 0x700 + target &&
        !(at(1)[4] & 255),
    );
  } else if (pc === 0x730) {
    const selector = ((acc << 4) & 240) | ((ram[25] & 15) ^ 8);
    check(at(3).at(-1) === selector && at(4)[1] === 0x739);
    if (steps[i - 1][0] !== 0x7d8) return;
    const count = ram[35],
      dest = ram.slice(0, 8),
      modulo = 10000000000000000n;
    check(!acc && selector === 8 && count === 255);
    let sum = digits(ram, 7);
    const add = digits(ram, 15);
    for (let n = 0; n < count; ++n) {
      const op = at(9 + 5 * n);
      check(op[0] === 0x738 && (op[3] & 255) === selector);
      for (let j = 7; j < op.length; j += 5)
        if (op[j] === 1) dest[op[j + 1]] = op[j + 4];
      sum = (sum + add) % modulo;
      check(digits(dest, 7) === sum);
    }
    const last = 5 + 5 * count;
    check(at(last + 1).at(-1) === 255 && at(last + 3)[1] === 0x838);
  } else if (pc === 0x702) {
    const hi = ram[(row[3] >> 11) * 256 + ram[24]] >> 4;
    check(!acc && at(2)[1] === (hi >= 5 ? 0x707 : 0x720));
    if (steps[i - 1][0] !== 0x7d8) return;
    check(ram[24] === 255 && !hi);
    for (let n = 0; n < 8; ++n) {
      const store = at(4 + 7 * n);
      check(store[0] === 0x725 && store.at(-4) === 255 - n && !store.at(-1));
    }
    check(at(60)[1] === 0x838);
  }
}
