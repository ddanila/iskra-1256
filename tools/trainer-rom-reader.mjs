// Reconstruct reads from reviewed widths and saved pre-instruction state.
// Compare per-session counts and first steps, including every bounded row.
import { readFileSync, writeFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { expandRows, next } from "./reader.mjs";

const root = "build/trainer-rom/";
const raw = readFileSync(root + "audit.json");
const audit = JSON.parse(raw);
const reader = JSON.parse(readFileSync("build/semantic/trainer.json"));
const index = new Map(audit.sessions.map(([name], i) => [name, i]));
const lines = reader.reader.lines;
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
let count = 0;
for (const path of reader.paths) {
  const bytes = readFileSync("build/semantic/" + path.file);
  assert.equal(sha(bytes), path.sha256);
  const {steps} = expandRows(JSON.parse(gunzipSync(bytes)));
  const id = index.get(path.session);
  assert.equal(steps.length, audit.sessions[id][1], path.session);
  assert.equal(!!path.prefix, audit.sessions[id][2]);
  const start = new Uint32Array(16384), hits = new Uint32Array(16384), tables = new Map();
  for (let i = 0; i < steps.length; i++) {
    const row = steps[i], pc = row[0];
    if (!hits[pc]++) start[pc] = i + 1;
    if (row[2] !== 3 && row[2] !== 4) continue;
    const slot = next(pc, (row[3] & 255) + (row[2] === 3 ? 2 : -(pc & 255)));
    assert.equal(slot, row[7]);
    const key = pc * 16384 + slot;
    if (!tables.has(key)) tables.set(key, [0, i + 1]);
    tables.get(key)[0]++;
  }
  const events = gunzipSync(readFileSync(root + "sessions/" + id + ".gz")).toString();
  let operands = 0, instructions = 0;
  for (const line of events.trim().split("\n")) {
    const [tag, p, a, , n, first] = line.split(" ");
    if (tag === "L") {
      const key = p * 16384 + Number(a);
      assert.deepEqual(tables.get(key), [+n, +first], path.session);
      tables.delete(key);
    } else if (tag === "O" || tag === "A") {
      assert.equal(hits[p], +n, path.session);
      assert.equal(start[p], +first, path.session);
      if (tag === "A") {
        assert.equal(next(+p, 1), +a);
        assert.equal(lines[p].fall, next(+p, 2));
        operands++;
      } else {
        assert.equal(p, a);
        instructions += +n;
        if (lines[p].fall === next(+p, 2)) operands--;
      }
    }
  }
  assert.equal(instructions, steps.length);
  assert.equal(operands, 0);
  assert.equal(tables.size, 0);
  count += steps.length;
}
assert.equal(count, reader.reader.total + reader.reader.prefixSteps);
const bits = {instruction:1, operand:2, table:4};
for (const [addr, mask] of audit.bounded.entries()) {
  let recorded = 0;
  for (const [, , tag] of reader.reader.prefixes[addr] || []) recorded |= bits[tag] || 0;
  assert.equal((recorded ^ mask) & ~audit.roles[addr], 0, "bounded roles at " + addr);
}
const report = {audit:sha(raw), revision:reader.research, paths:reader.paths.length, steps:count};
writeFileSync(root + "reader.json", JSON.stringify(report));
console.log(report);
