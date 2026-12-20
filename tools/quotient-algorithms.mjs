// The long division is shared. Only П7 has an identified caller that
// prepares a divisor of one and enters it with a nonzero result mode.
const quotient =
  "save numerator sign in B4, subtract signed scales in B2\nclear $10…17, start at pair $17\nif the difference is negative the quotient is zero\nelse subtract the denominator up to nine times for each digit\n  after digit one shift the divisor right once if more places remain\n  after later digits shift the remainder left and count down B2\n  stop at the units place or after filling pair $10\nA2 receives the signed quotient header";
const split =
  "B4 ← (ACC + B2) & $80\nfor each header in B2 and B3\n  discard the sign and extend bit six through bit seven\nreturn ACC zero";
const header =
  "A2 ← quotient header in ACC\nW2 ← 0 ≥ (A3 & 15)\nif W2 save the quotient in the work area, keep the remainder\nelse replace the first group by the quotient";
const limit =
  "all sixteen digits have been used\nclear the remainder at $00…07\nadd the remaining scale difference to fifteen\ninclude the numerator sign in the quotient header";
export const standardQuotient = {
  0x1055:
    "prepare $10 at $0F and zeros through $08\nB3 ← 0, A3 ← byte(A3 + 2)\nenter the split at $105C with divisor one",
  0x105c: quotient +
    "\nРГ uses 60 twice. Keep scale one in B3 for the remainder at $10CF.",
  0x1092: limit,
  0x109d: header,
  0x10a1:
    "A1 ← 0, RAM[$5A] ← A2\ncopy all eight pairs from $10…17 to $00…07 on page zero\nB2 ← RAM[$5A], return the integer part",
  0x10b5:
    "page BB at offset B7 receives A2\ncopy pairs $11+B1 through $17 after the header, carrying across pages\nB2 ← byte(B2+B3), normalize the remainder",
  0x1c08: split,
};
export const trainerQuotient = {
  0x00dd: split,
  0x0686: quotient,
  0x06bc: limit,
  0x06c7: header + "\nThe second exit is unobserved on the trainer.",
  0x06db:
    "page zero at offset B7 receives A2\ncopy pairs $11+B1 through $17 after the header\nB2 ← byte(B2+B3), normalize the remainder",
};

// All sixteen digits matter here. A binary64 cannot distinguish adjacent
// values at the top of the range. Work in units of the last decimal place.
function group(ram, end) {
  let x = 0n;
  for (let n = end; n > end - 8; --n) {
    const hi = ram[n] >> 4,
      lo = ram[n] & 15;
    if (hi > 9 || lo > 9)
      throw Error("Nondecimal input to the quotient calculation");
    x = x * 100n + BigInt(hi * 10 + lo);
  }
  return x;
}
const signed = (x) => (x & 63) - (x & 64);
export function predictQuotient(ram) {
  const sign = ram[34] & 128;
  let left = signed(ram[34]) - signed(ram[35]);
  let remainder = group(ram, 7),
    divisor = group(ram, 15);
  let digits = "",
    full = false;
  // П7's РГ splits seconds and then minutes with a divisor of 60.
  // Its scale is also saved in A0 at $112F, then restored to B3 at
  // $1070 or $1101. The mantissa subtraction still uses all pairs.
  const scale = signed(ram[35]);
  const sexagesimal = ram[35] === 1 && divisor === 6000000000000000n;
  if ((scale !== 0 && !sexagesimal) || divisor < 1000000000000000n)
    throw Error("Unexpected divisor in the quotient calculation");
  if (left >= 0) {
    const take = () => {
      const count = remainder / divisor;
      if (count > 9n) throw Error("Quotient digit exceeds nine");
      remainder -= count * divisor;
      return Number(count);
    };
    const first = take();
    if (first) digits += first;
    if (left > 0) divisor /= 10n;
    while (left > 0) {
      digits += take();
      remainder = (remainder * 10n) % 10000000000000000n;
      --left;
      if (digits.length === 16) {
        full = true;
        remainder = 0n;
        break;
      }
    }
  }
  return {
    remainder,
    divisor,
    divisorScale: scale & 255,
    left: left & 255,
    full,
    header: digits ? sign + digits.length - 1 + left : 0x40,
    quotient: BigInt(digits.padEnd(16, "0")),
  };
}
function after(steps, i, pc, ram) {
  const local = ram.slice(0, 0x30);
  for (let n = i; n < steps.length && n < i + 4096; n++) {
    const row = steps[n];
    if (row[0] === pc) return local;
    for (let k = row[2] < 3 ? 7 : row[2] < 5 ? 9 : 10; k < row.length; k += 5)
      if (row[k] === 1 && row[k + 1] < local.length)
        local[row[k + 1]] = row[k + 4];
  }
  throw Error("No exit at $" + pc.toString(16) + " after step " + (i + 1));
}
function checkCopy(steps, i, ram, check, p7) {
  const first = 0x11 + ram[33],
    page = p7 ? ram[43] : 0;
  let target = page * 256 + ram[39];
  const bytes = [ram[26], ...ram.slice(first, 0x18)];
  const end = p7 ? 0x10cf : 0x06e4;
  let count = 0;
  for (let k = i; k < Math.min(steps.length, i + 256); ++k) {
    const row = steps[k];
    if (row[0] === end) {
      check(count === bytes.length);
      return;
    }
    if (row.at(-5) === 1 && row.at(-4) === target) {
      check(row.at(-1) === bytes[count++]);
      target = p7 ? (target + 1) & 65535 : (target + 1) & 255;
    }
  }
  check(false);
}
export function checkQuotient(p7, steps, i, ram, check) {
  const row = steps[i],
    pc = row[0];
  const acc = row[3] & 255;
  if (pc === (p7 ? 0x1c08 : 0x00dd)) {
    const afterSplit = after(steps, i, p7 ? 0x1c1c : 0xf1, ram);
    check(
      afterSplit[36] === ((ram[34] + acc) & 128) &&
        afterSplit[34] === (signed(ram[34]) & 255) &&
        afterSplit[35] === (signed(ram[35]) & 255),
    );
  } else if (pc === (p7 ? 0x105c : 0x686)) {
    const expected = predictQuotient(ram);
    const result = after(steps, i, p7 ? 0x109e : 0x6c8, ram);
    check(acc === 0 && row[3] >> 11 === 0);
    check(
      group(result, 7) === expected.remainder &&
        group(result, 15) === expected.divisor,
    );
    check(
      group(result, 23) === expected.quotient && result[26] === expected.header,
    );
    check(
      result[34] === expected.left &&
        result[35] === expected.divisorScale &&
        result[27] === ram[27],
    );
  } else if (pc === (p7 ? 0x1092 : 0x6bc)) {
    const result = after(steps, i, p7 ? 0x109e : 0x6c8, ram);
    check(
      ram[26] === 15 &&
        group(result, 7) === 0n &&
        result[26] === ((ram[34] + 15 + ram[36]) & 255),
    );
  } else if (pc === (p7 ? 0x109d : 0x6c7)) {
    const mode = ram[27] & 15,
      branch = steps[i + 2];
    check(
      steps[i].at(-1) === acc &&
        (branch[3] & 255) === (-mode & 255) &&
        !!(branch[3] & 512) === !mode,
    );
    check(branch[1] === (p7 ? (mode ? 0x10a1 : 0x10b5) : mode ? 0x6cb : 0x6db));
  } else if (pc === 0x1055) {
    const start = after(steps, i, 0x105c, ram);
    check(
      !acc &&
        group(start, 15) === 1000000000000000n &&
        !start[35] &&
        start[27] === ((ram[27] + 2) & 255),
    );
  } else if (pc === 0x10a1) {
    const result = after(steps, i, 0x10ac, ram);
    check(
      !acc &&
        result[34] === ram[26] &&
        ram.slice(16, 24).every((pair, n) => pair === result[n]),
    );
  } else checkCopy(steps, i, ram, check, p7);
}
