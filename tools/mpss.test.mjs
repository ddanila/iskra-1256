import assert from "node:assert/strict";
import {
  basic,
  sampleBasic,
  route,
  drawing,
  score,
  exam,
  shuffle,
} from "./mpss.mjs";

assert.deepEqual(basic(sampleBasic), [4]);
assert.deepEqual(
  basic("20 print -(1+2)*3+8/2/2\n10 GOTO 20\n30 END\n40 PRINT Z"),
  [-7],
);
assert.deepEqual(basic("10 LET X=1\n10 LET X=0\n20 PRINT X"), [0]);
assert.throws(() => basic("10 END\n20 PRINT @"), { offset: 16 });
for (const input of [
  "10 GOTO 10",
  "20 GOTO 30",
  "10 PRINT 1/0",
  "10 LET A=3+",
  "10 PRINT X",
  "10 PRINT (1",
  "10 PRINT 3 2",
])
  assert.throws(() => basic(input));
assert.deepEqual(
  shuffle(["A", "B", "C"], () => 0),
  ["B", "C", "A"],
);
assert.equal(score(exam.map((q) => q[2])).grade, 5);
assert.equal(score(exam.map((q) => q[3])).grade, 2);
assert.throws(() => score([]));
for (const format of ["A3", "A4", "A5"])
  for (const [kind, first, size] of [
    ["drawing", true, 55],
    ["spec", true, 40],
    ["text", true, 40],
    ["spec", false, 15],
    ["text", false, 15],
  ]) {
    const d = drawing(format, kind, first);
    assert.equal(d.size, size);
    assert.equal(d.width - 5 - d.left, 185);
    for (const [x, y, u, v] of d.lines)
      assert.ok(x >= 20 && y >= 5 && u <= d.width - 5 && v <= d.height - 5);
  }
assert.deepEqual(drawing("A4", "spec", false).routines, [10, 9, 7]);
assert.deepEqual(
  [0, 1, 2].map((i) => [route(i).read[2], route(i).restore[1]]),
  [
    ["5 · 015-55", "3 · 015-55"],
    ["1 · 015-11 ADC", "2 · 015-10 DAC"],
    ["6 · 015-55", "4 · 015-55"],
  ],
);
