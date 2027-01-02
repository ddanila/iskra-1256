import assert from "node:assert/strict";
import { printedTest } from "../ino.mjs";
import { raya, runBasic, expression } from "./languages.mjs";
import {
  poll,
  sheet,
  compare,
  records,
  flight,
  queens,
  ticket,
} from "./classroom.mjs";
const star = raya(printedTest);
assert.equal(star.path.length, 18);
assert.ok(
  Math.hypot(star.x - star.path[0][0], star.y - star.path[0][1]) < 1e-8,
);
assert.equal(
  raya(printedTest.replace("9,30", "1,30")).trace.at(-1).vars.B,
  999,
);
assert.throws(() => raya("АЛГ А\nНАЧ\nА\nКОН"));
assert.throws(() => raya("АЛГ А\nНАЧ\nПОКА 1 НЦ\nКЦ\nКОН"));
assert.equal(expression("2^3^2", {}), 512);
assert.equal(expression("-2^2", {}), -4);
assert.deepEqual(
  runBasic(
    "10 INPUT X\n20 FOR I=X TO 1 STEP -1\n30 GOSUB 90\n40 NEXT I\n50 IF I=0 THEN 70\n60 PRINT 99\n70 END\n90 PRINT SQR(I^2)\n100 RETURN",
    [3],
  ).out,
  ["3", "2", "1"],
);
assert.throws(() => runBasic("10 GOTO 10"));
assert.equal(compare("син* + м?р !нет || море", "синий мир").score, 1);
assert.equal(compare("син* + мир", "синий новый мир").score, 0.5);
assert.equal(compare("cat dog", "dog cat").score, 0.5);
assert.deepEqual(poll("a 1-\nb 01"), [
  [1, 1, 1, 0],
  [2, 0, 1, 1],
]);
assert.throws(() => poll("a 1\na 0"));
const q = records(
  "name;W#;H#\nA;2;3\nB;3;5\nC;1;9",
  "AREA=W*H",
  "W>=2&H>4|name=A",
  "-AREA",
  "name,AREA",
);
assert.deepEqual(q.rows, [
  ["B", 15],
  ["A", 6],
]);
assert.equal(q.stats.AREA.mean, 10.5);
assert.deepEqual(
  sheet("A5", "spec", false, "ID", "1;2;3;Nut;X;4").routines,
  [12, 9, 7],
);
assert.equal(
  sheet("A4", "text", true, "ID", "Title").commands.at(-1),
  'TEXT 21 14 "Title"',
);
assert.throws(() => sheet("A5", "text", true, "ID", "x\n".repeat(90)));
assert.equal(flight([[0, 0]]).status, "Bound orbit");
assert.equal(flight([[2, 0]]).status, "Escape");
assert.equal(flight([[0, 50]]).status, "Surface contact");
assert.equal(queens("a1 b5 c8 d6 e3 f7 g2 h4").won, true);
assert.throws(() => queens("a1 b2"));
assert.equal(ticket("999999").next, "000000");
assert.equal(
  flight([[0.25, 0.05], ...Array(19).fill([0, 0]), [-0.25, 0]], true).status,
  "Docked",
);
assert.equal(compare("one = two", "two one").score, 1);
assert.equal(compare("one = two", "two three one").score, 0.5);
assert.equal(compare("one & two", "two three one").score, 1);
assert.equal(compare("one missing | one", "one").score, 0.5);
assert.equal(compare("one missing || one", "one").score, 1);
assert.equal(compare("one missing || one", "one", 0.5).pattern, "one missing");
assert.equal(compare("one", "one two", 1, "one").excessive, true);
assert.ok(
  star.trace.every(
    (step, i) => !i || star.trace[i - 1].strokes <= step.strokes,
  ),
);
