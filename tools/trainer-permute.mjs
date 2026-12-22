// Generate the independent oracle once per campaign, outside native execution.
import { predictQuotient } from "./quotient-algorithms.mjs";

const smoke = process.argv[2] === "smoke";
const rows = [];
function packed(value) {
  return Buffer.from(String(value).padEnd(16, "0"), "hex").reverse();
}
function emit(id, kind, numerator, scale, divisor, mode = 0) {
  const operands = Buffer.concat([packed(numerator), packed(divisor)]);
  const ram = Buffer.alloc(48);
  operands.copy(ram);
  ram[34] = scale & 255;
  const q = predictQuotient(ram);
  // Check integer cases a second way without following the firmware's
  // shifts, pair cursor, or digit-count algorithm.
  if (id.startsWith("int-")) {
    const whole = BigInt(numerator) / BigInt(divisor);
    const header = whole ? (scale & 128) + String(whole).length - 1 : 0x40;
    if (q.header !== header || q.quotient !== BigInt(String(whole).padEnd(16, "0")))
      throw Error("Integer reference disagreement at " + id);
  }
  // Only family 1 can replace operands. Family 2 starts exactly at SUB.L.
  const input = Buffer.alloc(20);
  input[0] = kind;
  if (kind === 1) {
    operands.copy(input, 1);
    input[17] = ram[34];
  }
  input[19] = mode;
  const low = mode & 15;
  const expected = Buffer.concat([
    ...[q.remainder, q.divisor, q.quotient].map((x) =>
      Buffer.from(String(x).padStart(16, "0"), "hex").reverse()),
    Buffer.from([q.header, q.left, q.divisorScale, mode, -low & 255,
      low ? 0 : 3, low ? 0xcb : 0xdb, 0]),
  ]);
  rows.push(id + " " + input.toString("hex") + " " + expected.toString("hex"));
}

emit("split-high-a", 0, "12345", 2, "2302585092994050");
for (let mode = 0; mode < 256; ++mode)
  emit("selector-" + mode, 2, "12345", 2, "2302585092994050", mode);

for (const sign of [0, 128]) {
  for (let n = 1; n <= 9999; ++n) {
    if (smoke && ![1, 7, 10, 123, 9999].includes(n)) continue;
    for (let d = 1; d <= 9; ++d)
      emit(`int-${sign ? "neg" : "pos"}-${n}-${d}`, 1, n, sign + String(n).length - 1, d);
  }
  for (const scale of [-63, -2, -1, 0, 1, 14, 15, 16, 17, 63])
    for (const [digits, divisor] of [["1", "3"], ["1", "1"], ["9999999999999999", "7"],
      ["1000000000000001", "9"], ["5", "3141592653589793"]])
      emit(`scale-${sign ? "neg" : "pos"}-${scale}-${digits}-${divisor}`,
        1, digits, sign | (scale & 127), divisor);
}

function permutations(prefix, rest) {
  if (!rest) emit("digits-" + prefix, 1, prefix, 7, 7);
  for (const c of rest) permutations(prefix + c, rest.replace(c, ""));
}
if (smoke) permutations("12345", "678");
else permutations("", "12345678");
process.stdout.write(rows.join("\n") + "\n");
