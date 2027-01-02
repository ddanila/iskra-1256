import assert from "node:assert/strict";
import {
  star,
  printedTest,
  beetle,
  tapes,
  correct,
  rewrite,
  models,
  questions,
  grade,
  accuracy,
  worksheet,
  sample,
  benchmark,
  arrayBenchmark,
} from "./ino.mjs";

assert.equal(star().source.join("\n"), printedTest);
assert.equal(star(5).source[4], "  ЗВЕЗДА(5,30,20,B)");
assert.equal(printedTest.split("\n")[4], "  ЗВЕЗДА(9,30,20,B)");
const { frames, path, centre } = star();
assert.equal(path.length, 18);
assert.ok(
  Math.hypot(path.at(-1)[0] - centre[0], path.at(-1)[1] - centre[1]) < 1e-10,
);
assert.deepEqual(
  frames.slice(-19).map(({ line, value }) => [line, value]),
  [
    [17, 60],
    [18, 8],
    [19],
    [13, 1],
    [14, 30],
    [15, 20],
    [16, 30],
    [17, 60],
    [18, 9],
    [19],
    [13, 0],
    [19],
    [20, 0],
    [21],
    [22],
    [24],
    [25],
    [6],
    [7],
  ].map(([line, value]) => [line, value]),
);
for (const args of [
  [1, 30, 20],
  [9, 5, 20],
  [9, 30, 180.5],
]) {
  assert.equal(star(...args).frames.at(-1).d, 999);
  assert.equal(star(...args).path.length, 0);
}
assert.equal(star(5, 20, 180).path.length, 10);
for (const model of models)
  assert.equal(rewrite(model).at(-1).join(" "), model.output);
assert.throws(() => rewrite({ ...models[0], input: "я ".repeat(31) }));
assert.throws(() => rewrite({ ...models[0], rules: Array(121).fill("а→б") }));
assert.equal(rewrite(models[2])[5][4], "стоI-ати");
for (const alternate of [true, false]) {
  assert.match(beetle("дом", alternate).at(-1).grid, /д о м/);
  assert.match(
    beetle("полет", alternate).at(-1).grid,
    alternate ? /л у н а/ : /з е м л я/,
  );
}
assert.equal(beetle("лесенка").length, 13);
const outputs = [
  "     *",
  "        *",
  "928000",
  "азбука",
  "лиса на лугу",
  "лиса алиса",
];
tapes.forEach(([key, s], i) =>
  assert.equal(correct(key, s).at(-1).text, outputs[i]),
);
assert.equal(correct("максимум", "азбука").at(-1).box, "у");
assert.equal(correct("плюс1", "999").at(-1).text, "1000");
questions.forEach(([, s], index) => assert.equal(grade(index, s).score, 1));
assert.equal(grade(0, "порядка и отношений").score, 0);
assert.equal(grade(1, "неустойчивые").score, 1 / 3);
assert.deepEqual(
  [109, 110, 120, 140].map((x) => accuracy(x, 100)),
  ["excellent", "good", "satisfactory", "outside"],
);
const sheet = worksheet(sample);
assert.equal(sheet.sum, 48);
assert.equal(sheet.mean, 16);
assert.equal(sheet.rms, Math.sqrt(800 / 3));
assert.deepEqual(
  worksheet(sample, "area", 15).rows.map((r) => r.area),
  [16, 20],
);
assert.equal(worksheet(sample, "name", 30).mean, null);
assert.throws(() => worksheet("Ангар 3"));
const bench = benchmark(() => 0.5);
assert.equal(bench.printed, 994.5);
assert.equal(bench.accumulated, 0);
assert.deepEqual(arrayBenchmark(), {
  calls: 1000,
  stores: 5000,
  cells: Array(5).fill(1499),
});
