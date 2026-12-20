// Rounding an operand at the guard pair and carrying into a retained
// pair are shared. The order in which the caller rounds is significant.
const round =
  "A0 ← B1 (first discarded pair)\nif high(RAM[page:A0]) ≥ 5 carry one into the next pair\nelse clear A0 and all lower pairs of this group\nB1 = 3 retains eight digits of group zero\nB1 = 0 retains fourteen";
const carry =
  "repeat\n  A0 ← byte(A0 + 1)\n  if A0.low ≥ 8 increment B2 and seed the previous pair with $10\n  else add $67 to RAM[page:A0] to test both carries\n  if W2 repeat past $99\n  else add $07 for a units carry or $01 otherwise\nfill downward with zeros after writing the corrected pair";
const multiply =
  "combine the signs in B4 and extend the two scales\nround group zero at B1 before multiplying\nB2 ← byte(B3 + B2 + 1) using the adjusted scale\nstart the product with the second group at offset eight";
export const standardPower = { 0x1602: multiply, 0x17a4: round, 0x17ab: carry };
export const trainerPower = {
  0x0302: multiply,
  0x0700: round,
  0x0707: carry,
  0x0800:
    "select RAM page zero and load the precision\nif (B3 & $7F) ≠ 0 run the power sequence at $0842\nelse A3.low ← 4\nif RAM[$0F] ≥ $90 run the power sequence\nelse count products at $0812",
  0x0812:
    "BE ← high(RAM[$0F])\nB1 ← byte(B1 − 1)\nsave the exponent header in B5, the base header in A4\nB3 ← B2\ncopy the base into the second group\nenter the decrement before the first product",
  0x0842:
    "ACC ← 14\ncall the arithmetic sequence through $005F\nreturn through $0846 to the expression evaluator",
  0x096e:
    "digit ← high(RAM[page:A0])\nif digit + 7 ≥ 16 call the pair carry routine\nelse replace the pair by (digit + 1) × 16\nclear the preceding pairs down to the group boundary",
  0x3a95:
    "if RAM[$3D] ≠ 0 pass selector 14 through $3A4C\nelse test the sign in B3\nfor a nonnegative integer copy bit four of the base type into $3D\nfor a negative exponent use a real result or the FORTRAN integer rule",
};

export function checkPower(p7, steps, i, ram, check) {
  const at = (n) => steps[i + n],
    to = (n) => at(n)[1],
    pc = at(0)[0],
    acc = at(0)[3] & 255;
  const before = (n) => at(n)[3] & 255;
  function seek(target, start = 1, max = 128) {
    for (let n = start; n <= start + max && i + n < steps.length; n++)
      if (at(n)[0] === target) return n;
    throw Error(
      "Missing power or rounding step $" +
        target.toString(16) +
        " at " +
        (i + 1),
    );
  }
  function store(n, addr, value) {
    const t = at(n);
    return t.at(-5) === 1 && t.at(-4) === addr && t.at(-1) === value;
  }
  const page = (at(0)[3] >> 11) * 256,
    a0 = ram[24],
    b1 = ram[33],
    b2 = ram[34],
    b3 = ram[35];
  if (pc === (p7 ? 0x17a4 : 0x700)) {
    const v = ram[page + b1],
      inc = v >> 4 >= 5;
    check(!acc && store(1, 24, b1) && at(3).at(-4) === page + b1);
    check(to(4) === (inc ? (p7 ? 0x17ab : 0x707) : p7 ? 0x17cb : 0x720));
    if (!inc) {
      // The store at the bottom of the group also runs. A0 points
      // one byte below the group on return.
      let j = p7 ? 5 : 6;
      for (let pos = b1; pos >= (b1 & 248); --pos, j += 7)
        check(store(j, page + pos, 0) && store(j + 2, 24, (pos - 1) & 255));
      check(at(j)[2] === 2);
    }
    return;
  }
  if (pc === (p7 ? 0x17ab : 0x707)) {
    const next = (a0 + 1) & 255,
      pair = ram[page + next];
    const over = (next & 15) >= 8;
    check(!acc && store(1, 24, next));
    check(to(4) === (over ? (p7 ? 0x17c5 : 0x71a) : p7 ? 0x17b1 : 0x70d));
    if (over) {
      check(store(6, 34, (b2 + 1) & 255) && store(8, 24, a0));
      check(store(p7 ? 10 : 11, page + a0, 16));
    } else {
      check(to(7) === (pair >= 0x99 ? pc : pc + 11));
      if (pair < 0x99) {
        const correction = (pair & 15) >= 9 ? 7 : 1;
        const j = seek(p7 ? 0x17cb : 0x725, 8, 10);
        check(store(j, page + next, (pair + correction) & 255));
      }
    }
    return;
  }
  if (pc === (p7 ? 0x1602 : 0x302)) {
    const guard = seek(pc + 2, 1, 64);
    check(!acc && to(guard) === (p7 ? 0x17a4 : 0x700));
    const sum = seek(pc + 4, guard, 130);
    const extend = (x) => (x & 64 ? x | 128 : x & 127);
    const sign = seek(p7 ? 0x1c0b : 0xe0, 1, 16);
    check(store(sign, 36, (b2 ^ b3) & 128));
    check(page === 0 && b1 < 8);
    // Carry reaches the scale only if all retained pairs round over.
    let carry = ram[b1] >> 4 >= 5;
    for (let n = b1 + 1; n < 8; n++) carry = carry && ram[n] >= 0x99;
    const right = extend(b3),
      left = (extend(b2) + Number(carry)) & 255;
    check(at(sum).at(-1) === right && at(sum + 1).at(-1) === left);
    check(store(sum + 2, 34, (left + right + 1) & 255));
    return;
  }
  switch (pc) {
    case 0x3a95: {
      const real = ram[0x3d] !== 0;
      check(!acc && to(2) === (real ? 0x3aaa : 0x3a9a));
      if (real) check(before(4) === 14 && to(4) === 0x3a4c);
      else {
        const neg = (b3 & 128) !== 0;
        check(to(5) === (neg ? 0x3aae : 0x3a9f));
        if (!neg) check(store(8, 0x3d, ram[0x44] & 16));
        else {
          check(to(8) === (ram[56] ? 0x3ab7 : 0x3ab3));
          if (ram[56])
            check(to(seek(0x3ab9, 8)) === (ram[68] & 16 ? 0x3ab3 : 0x3abb));
        }
      }
      break;
    }
    case 0x800: {
      const wide = (b3 & 127) !== 0;
      const scale = seek(0x807);
      check(!acc && to(scale) === (wide ? 0x842 : 0x809));
      if (!wide) {
        check(store(scale + 2, 27, (ram[27] & 240) | 4));
        const first = seek(0x810, scale);
        check(to(first) === (ram[15] >= 0x90 ? 0x842 : 0x812));
      }
      break;
    }
    case 0x812: {
      check(!acc && store(1, 46, ram[15] >> 4) && store(3, 33, (b1 - 1) & 255));
      check(store(5, 37, b3) && store(7, 28, b2) && store(9, 35, b2));
      check(
        store(11, 25, 8) &&
          store(12, 24, 0) &&
          before(seek(0x822, 13, 170)) === 0,
      );
      break;
    }
    case 0x842:
      check(!acc && before(1) === 14 && to(1) === 0x05f);
      break;
    case 0x96e: {
      const digit = ram[page + a0] >> 4;
      check(!acc && to(2) === (digit >= 9 ? 0x979 : 0x973));
      if (digit < 9) check(store(6, page + a0, (digit + 1) * 16));
      else check(to(3) === 0x707);
      break;
    }
    default:
      throw Error("Unreviewed power operation");
  }
}
