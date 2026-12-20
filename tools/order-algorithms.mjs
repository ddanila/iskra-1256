// The trainer and П7 use the same test but put the source operands in
// different groups. Keep the two physical groups explicit throughout.
const order =
    "first ← (B2, pairs 7 down to 0)\nsecond ← (B3, pairs 15 down to 8)\nif signs differ, succeed when first is positive\nif both negative, exchange their magnitudes\ncompare sign-extended seven-bit scales, then pairs from the high end\nsucceed only if first is greater",
  match =
    "copy B2 and B3 to pair 0 and pair 8\nfor j = 0 to 7\n  if pair[j] ≠ pair[j + 8] fail at once\nsucceed after the carry from 15 to 16",
  standard = "\nreturn ACC = 0 on success, 1 on failure",
  trainer = "\nput 0 on success or 1 on failure in B4, then dispatch by A3.low";

export const standardOrder = {
  0x1ecb:
    "statement_flag ← ACC\nif low(B4) = 0 locate the target using $1ED0\nelse skip the lookup and advance at $1ED7",
  0x1163:
    "exchange headers and all eight pairs\nuse $1165 to test second > first",
  0x1165: order + standard,
  0x1196: match + standard,
};
export const trainerOrder = {
  0x33c:
    "exchange headers and all eight pairs\nuse $033E to test second > first",
  0x33e: order + trainer,
  0x370: match + trainer,
  0x386: "B3 ← B3 XOR $80\nuse the shared signed addition at $038A",
  0x3d9f:
    "B2 ← B2 XOR $80\nadd the left operand and the negated right operand at $3D97",
  0x3fe2:
    "selector ← ACC + $40\n$40 tests left < right, $50 tests right < left, $60 tests equality\ncall $0847 in П10 and return through $3FE7 with W1 set on success",
  0x3d1f:
    "if W1 then result ← 0 else result ← 1\nstore the complement at $3D22 for #, ≤ and ≥",
  0x3dab:
    "if W1 then result ← 1 else result ← 0\nstore the direct result at $3D22",
  0x3d22:
    "expression_flags ← ACC\nexpression_bit_five ← $20\nresume the precedence test",
};

// Compare from the pre-entry bytes. No conversion to a host number is
// necessary, even for an out-of-range digit in either group.
export function compareFields(ram, equality, reverse = false) {
  let first = 0,
    second = 8;
  const header = (x) => ram[34 + x / 8],
    scale = (x) => ((header(x) & 127) ^ 64) - 64;
  if (equality) {
    if (header(first) !== header(second)) return { success: false, index: 0 };
    for (let j = 1; j < 8; j++)
      if (ram[j] !== ram[j + 8]) return { success: false, index: j };
    return { success: true, index: 7 };
  }
  if (reverse) [first, second] = [second, first];
  if ((header(first) ^ header(second)) & 128)
    return { success: header(first) < 128, reason: "sign" };
  if (header(first) & 128) [first, second] = [second, first];
  if (scale(first) !== scale(second))
    return { success: scale(first) > scale(second), reason: "scale" };
  for (let j = 7; j >= 0; --j)
    if (ram[first + j] !== ram[second + j])
      return { success: ram[first + j] > ram[second + j], index: j };
  return { success: false, index: 0 };
}

export function checkOrder(p7, steps, i, ram, check) {
  const at = (n) => steps[i + n],
    [pc, , , state] = at(0),
    acc = state & 255,
    store = (n, address, value) =>
      at(n).at(-5) === 1 && at(n).at(-4) === address && at(n).at(-1) === value;
  function find(site, start = 0, limit = 500) {
    for (let n = start; n < start + limit && i + n < steps.length; ++n)
      if (at(n)[0] === site) return n;
    throw Error(
      "Missing comparison step at " + site.toString(16) + " after #" + (i + 1),
    );
  }
  switch (pc) {
    case 0x1ecb:
      check(
        store(0, 0x66, acc) && at(2)[1] === (ram[36] & 15 ? 0x1ed7 : 0x1ed0),
      );
      break;
    case 0x3d9f:
    case 0x386: {
      const header = pc === 0x386 ? 35 : 34;
      check(
        !acc &&
          store(2, header, ram[header] ^ 128) &&
          (pc === 0x386 ? at(2)[1] === 0x38a : at(3)[1] === 0x3d97),
      );
      break;
    }
    case 0x3d1f:
    case 0x3dab: {
      const value = Number(Boolean(state & 256) === (pc === 0x3dab));
      check(
        at(0)[1] ===
          (pc === 0x3d1f
            ? value
              ? 0x3d21
              : 0x3d22
            : value
              ? 0x3d21
              : 0x3dad) && store(find(0x3d22, 1, 2), 66, value),
      );
      break;
    }
    case 0x3d22:
      check(store(0, 66, acc) && store(2, 60, 32) && at(2)[1] === 0x3d28);
      break;
    case 0x3fe2: {
      const target = new Map([
          [0, 0x33e],
          [16, 0x33c],
          [32, 0x370],
        ]).get(acc),
        { success } = compareFields(ram, acc === 32, acc === 16),
        n = find(0x3fe7);
      check(
        at(2)[1] === 0x847 &&
          (at(2)[3] & 255) === acc + 64 &&
          at(find(0x854))[1] === target &&
          (at(n)[3] & 255) === 0 &&
          at(n).at(-4) === 36 &&
          at(n).at(-1) === Number(!success) &&
          Boolean(at(n + 1)[4] & 256) === success,
      );
      break;
    }
    default: {
      check(!acc);
      const swapped = pc === (p7 ? 0x1163 : 0x33c),
        same = pc === (p7 ? 0x1196 : 0x370),
        { success, index, reason } = compareFields(ram, same, swapped);
      let begin = 0;
      if (swapped) {
        begin = find(p7 ? 0x1165 : 0x33e, 1);
        check(at(0)[1] === (p7 ? 0x1b00 : 0x06e9));
      }
      if (same) {
        check(store(4, 0, ram[34]) && store(6, 8, ram[35]));
        for (let j = 0; j <= index; ++j) {
          const n = 7 + 9 * j;
          check(
            at(n).at(-4) === j &&
              at(n + 1).at(-4) === 8 + j &&
              at(n + 3)[1] ===
                (j === index && !success
                  ? p7
                    ? 0x1194
                    : 0x36d
                  : p7
                    ? 0x11a3
                    : 0x37d),
          );
        }
      } else {
        const sign = find(p7 ? 0x116a : 0x343, begin);
        check(
          at(sign)[1] ===
            (reason === "sign" ? (p7 ? 0x1179 : 0x352) : p7 ? 0x116c : 0x345),
        );
        if (index !== undefined) {
          let n = find(p7 ? 0x1184 : 0x35d, sign);
          for (let j = 7; j >= index; --j) {
            if (j !== 7) n = find(p7 ? 0x1184 : 0x35d, n + 1);
            check(at(n).at(-4) === 8 + j && at(n + 2).at(-4) === j);
          }
        }
      }
      if (p7) {
        const ret = success ? (reason ? 0x117d : 0x11a9) : 0x1195;
        const n = find(ret, begin);
        check((at(n)[3] & 255) === Number(!success) && at(n)[2] === 2);
      } else {
        const n = find(0x07d8, begin);
        check(
          store(n - (success ? 2 : 3), 36, Number(!success)) &&
            (at(n)[3] & 255) === (ram[27] & 15),
        );
      }
    }
  }
}
