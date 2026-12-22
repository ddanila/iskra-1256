// Decimal magnitudes use an integer coefficient and a power of ten.
// No native firmware code or floating point operations in the reference.
const [op, digits, size] = process.argv.slice(2);
const p = Number(digits), mul = op === "mul";
const ten = (n) => 10n ** BigInt(n);
const packed = (n) => Buffer.from(String(n).padEnd(16, "0"), "hex").reverse();
function operand(text) {
  const [whole, exp = "0"] = String(text).split("e");
  const mag = BigInt(whole.replace("-", ""));
  const scale = Number(exp) + String(mag).length - 1;
  if (scale < -64 || scale > 63 || mag >= ten(16)) throw Error(text);
  return { m: mag * ten(16 - String(mag).length), scale,
    header: mag ? (whole.startsWith("-") ? 128 : 0) | (scale & 127) : 64 };
}

// Normalize an exact rational and round magnitude half up.
function result(a, b) {
  let n = mul ? a.m * b.m : a.m;
  let d = mul ? ten(30) : b.m;
  if (!d) return Buffer.from("00000000000000000001", "hex");
  if (!n) return Buffer.from("00000000000000004000", "hex");
  let scale = a.scale + (mul ? b.scale : -b.scale);
  if (n >= 10n * d) { d *= 10n; scale++; }
  if (n < d) { n *= 10n; scale--; }
  const significant = n * ten(p - 1);
  let rounded = (2n * significant + d) / (2n * d);
  if (rounded === ten(p)) { rounded /= 10n; scale++; }
  const out = Buffer.alloc(10);
  if (scale > 63) out[9] = 2;
  else if (scale < -64) out[9] = 3;
  else {
    packed(rounded).copy(out);
    out[8] = (scale & 127) | ((a.header ^ b.header) & 128);
  }
  return out;
}

// Track the remainder independently as a single BigInt. The first
// quotient digit is saved in B4. Later places use two interleaved,
// shifted divisor groups. $0793 adds three to the selector digit, so
// the second shifted subtraction has a unit bias for leading digits 5–9.
function division(a, b, bias = true) {
  let rem = a.m, scale = a.scale - b.scale;
  function take(unit) {
    const digit = rem / unit;
    if (digit > 9n) throw Error("nondecimal quotient digit");
    rem %= unit;
    return digit;
  }
  let q = take(b.m);
  if (!q) {
    --scale;
    q = take(b.m / 10n);
    rem *= 10n;
  }
  const aligned = b.m / 100n;
  for (let k = 1; k <= p; ++k) {
    const selector = k === 2 ? b.m / ten(15) : k < 4 ? 0n : (aligned / ten(k - 4)) % 10n;
    const unit = b.m / ten(k) + (bias && selector >= 5n ? 1n : 0n);
    q = q * 10n + take(unit);
  }
  return {q, scale};
}

let lines = "";
function emit(id, left, right, family = 1) {
  const a = operand(left), b = operand(right);
  const x = mul ? b : a, y = mul ? a : b;
  const input = Buffer.alloc(20);
  if (family) {
    input[0] = 1;
    packed(x.m).copy(input, 1);
    packed(y.m).copy(input, 9);
    input[17] = x.header;
    input[18] = y.header;
  }
  const ideal = result(a, b);
  const rounded = { ...b };
  const expected = Buffer.alloc(32);
  if (mul) {
    const unit = ten(16 - p);
    expected[30] = Number((b.m * 10n / unit) % 10n);
    rounded.m = ((b.m + unit / 2n) / unit) * unit;
    if (rounded.m === ten(16)) { rounded.m /= 10n; rounded.scale++; }
    packed(rounded.m).copy(expected, 10);
    expected[18] = !b.m ? 192 : rounded.scale & 255;
  }
  result(a, rounded).copy(expected);
  expected[29] = (14 - p) / 2;
  // Exact normalized value through the guard digit, before output rounding.
  if (a.m && rounded.m) {
    let n = mul ? a.m * rounded.m : a.m;
    let d = mul ? ten(30) : rounded.m;
    let e = a.scale + (mul ? rounded.scale : -rounded.scale);
    if (n >= 10n * d) { d *= 10n; e++; }
    if (n < d) { n *= 10n; e--; }
    let guard = n * ten(p) / d;
    if (!mul) {
      const split = division(a, b);
      if (split.scale !== e) throw Error("division scale mismatch");
      guard = split.q;
      const finish = (q) => result({ ...a, m: q * ten(15 - p), scale: e },
                                   { m: ten(15), scale: 0, header: b.header });
      const predicted = finish(guard);
      predicted.copy(expected);
      // A division discrepancy is attributed to the control bit only if
      // dropping its extra unit alone recovers the ideal rounded value.
      if (!predicted.equals(ideal) && !finish(division(a, b, false).q).equals(ideal))
        throw Error("Unclassified division difference " + id);
    }
    packed(guard).copy(expected, 19);
    expected[27] = e & 255;
    expected[28] = Number(mul && a.m * rounded.m < ten(31));
  }
  lines += [id, input.toString("hex"), expected.toString("hex"), ideal.toString("hex")].join(" ") + "\n";
  if (lines.length > 65536) { process.stdout.write(lines); lines = ""; }
}

emit("cold", 9, 3, 0);
const integers = size === "smoke" ? [-99,-9,-3,-1,0,1,2,3,7,8,9,64,99]
  : Array.from({length:199}, (_, i) => i - 99);
for (const a of integers)
  for (const b of integers) emit(`pair-${a}-${b}`, a, b);

function permutations(prefix, rest) {
  if (!rest) emit("digits-" + prefix, prefix, 7);
  for (const c of rest) permutations(prefix + c, rest.replace(c, ""));
}
if (size === "smoke") permutations("12345", "678");
else permutations("", "12345678");

for (const g of [4,5,6]) {
  const value = "1" + "2".repeat(p - 1) + g;
  emit("guard-" + g, mul ? 1 : value, mul ? value : 1);
  emit("carry-" + g, mul ? 1 : "9".repeat(p) + g, mul ? "9".repeat(p) + g : 1);
}
for (const exponent of [-64,-63,-1,0,1,62,63])
  for (const shift of [-1,0,1])
    emit(`scale-${exponent}-${shift}`, "1e" + exponent, "1e" + shift);
for (const [a,b] of [[1,128],[1,6],[1,7],[1,999],[999999,999999],[1,1000],
                      [7,125],[999999,7],[123456,789],[88,9999],[1,3],[2,3]])
  emit(`boundary-${a}-${b}`, a, b);
for (const x of [3,7,9]) {
  const v = "1" + "0".repeat(p-1) + "5";
  emit("double-" + x, x, v);
  emit("swapped-" + x, v, x);
}
process.stdout.write(lines);
