// Failed grammar alternatives on П9. Keep the low-digit test at $2392
// distinct from the ordinary action decoder and the later three-way switch.
import { hex } from "./reader.mjs";

export const skipAlgorithms = {
  0x238b:
    "head ← ACC from the П10 grammar page\nA0 ← head, RAM[$4A] ← head\nif low(RAM[$36]) = 0, decode normally at $2359\nelse skip at $2394",
  0x2394:
    "if A0 < $20, advance twice (rule and argument)\nelse if A0 & $C0 ≠ $80, advance once\nelse if A0 & $10, advance twice\nelse if A0 & $20, advance once\nelse use the skip table at $23AB",
  0x23aa:
    "with A0 in $80…$8F, index by its low digit\n$80 skips two bytes, $81 tests mode and $82 returns\n$83…$86 and $88 go to $23F5, $8A to $23FA\nall others, including $87 and $8E, advance once",
  0x23c1:
    "if low(RAM[$35]) = 0, enter $23FB with ACC zero\nelse clear RAM[$36] and advance to the next record",
  0x23f5:
    "A0 ← byte(A0 − $83) by adding $7D\nACC ← 2 via $23F9 and $23FA\nuse column two of $23FB, then reload A0 at $2400",
  0x23fb:
    "ACC = 0 from $23C4 → restore the cursor pair\nACC = 1 from $8A → clear the switch\nACC = 2 from the biased group → use A0 at $2400",
  0x2400:
    "select by A0 from $23F8\n0 or 2 → scan through $84 or $86\n1 → drop two stack bytes, then clear the flags\n3 → clear the flags, 5 → set mode one and restore the alternative\n4 has no input here because $87 goes to $237F",
};

const heads = [
  0x23bd, 0x23c1, 0x23ca, 0x23f5, 0x23f5, 0x23f5, 0x23f5, 0x237f,
  0x23f5, 0x237f, 0x23fa, 0x237f, 0x237f, 0x237f, 0x237f, 0x237f,
];
const switches = [0x244b, 0x24aa, 0x2400];
const actions = [0x2409, 0x2414, 0x241e, 0x2418, undefined, 0x2428];

export function skipRoute(head) {
  if (head < 32) return 0x23bd;
  if ((head & 192) !== 128) return 0x237f;
  if (head & 16) return 0x23bd;
  if (head & 32) return 0x237f;
  return 0x23aa;
}

export function checkSkip(steps, i, ram, check) {
  const at = (n) => steps[i + n],
    [pc, , , state] = at(0),
    acc = state & 255,
    head = ram[24],
    store = (n, a, v) =>
      at(n).at(-5) === 1 && at(n).at(-4) === a && at(n).at(-1) === v;
  switch (pc) {
    case 0x238b:
      check((state >> 11) === (at(5)[4] >> 11) &&
            store(0, 24, acc) && store(2, 0x4a, acc) &&
            at(3).at(-4) === 0x36 && at(3).at(-1) === ram[0x36] &&
            at(5)[1] === (ram[0x36] & 15 ? 0x2394 : 0x2359));
      break;
    case 0x2394: {
      const n = head < 32 ? 2 : (head & 192) !== 128 ? 6 : head & 16 ? 9 : 12;
      check(!acc && at(n)[1] === skipRoute(head));
      break;
    }
    case 0x23aa:
      check(!acc && (head & 240) === 128 && at(1)[7] === 0x23ad + (head & 15) &&
            at(1)[1] === heads[head & 15]);
      break;
    case 0x23c1:
      check(!acc && (ram[0x35] & 15)
        ? at(2)[1] === 0x23c6 && store(3, 0x36, 0)
        : !acc && at(2)[1] === 0x23fb && !(at(3)[3] & 255));
      break;
    case 0x23f5:
      check(!acc && heads[head - 128] === pc && store(2, 24, head - 131) &&
            at(5)[1] === 0x2400 && at(7)[1] === actions[head - 131]);
      break;
    case 0x23fb:
      check(at(0)[1] === switches[acc] && at(0)[7] === 0x23fd + acc);
      break;
    case 0x2400:
      check(!acc && at(1)[1] === actions[head] && at(1)[7] === 0x2403 + head);
      break;
  }
}

// This is an exclusion under the reviewed incoming edges. A forged return
// into the middle of this sequence would invalidate that premise.
export function checkSkipGraph(rom, incoming, flags, readers) {
  function requireAt(pc, ok) {
    if (!ok) throw Error("Review skip selector at " + hex(pc));
  }
  for (const [start, bytes] of [
    [0x238b, "f0b0254a2436682c59b021e02dbdb021c020802c7fb021102cbdb021202c7f903023"],
    [0x23c1, "2435682cfb"],
    [0x23f5, "b0237df06c6c30244baa00b0302409141e181128"],
  ]) {
    let pc = start;
    for (const byte of bytes.match(/../g)) {
      requireAt(pc, rom[pc] === parseInt(byte, 16));
      ++pc;
    }
  }
  const sources = (pc, ...from) => requireAt(pc,
    incoming[pc]?.length === from.length && from.every(x => incoming[pc].includes(x)));
  function chain(...pcs) {
    for (let i = 1; i < pcs.length; ++i) sources(pcs[i], pcs[i - 1]);
  }
  chain(0x238b, 0x238c, 0x238d, 0x238f, 0x2391, 0x2392, 0x2394, 0x2395,
        0x2397, 0x2399, 0x239a, 0x239c, 0x239e, 0x23a0, 0x23a1, 0x23a3,
        0x23a5, 0x23a6, 0x23a8, 0x23aa, 0x23ab);
  chain(0x23ab, 0x23c1, 0x23c3, 0x23c4);
  chain(0x23ab, 0x23f5, 0x23f6, 0x23f8, 0x23f9);
  sources(0x23fa, 0x23ab, 0x23f9);
  sources(0x23fb, 0x23c4, 0x23fa);
  chain(0x23fb, 0x2400, 0x2401);
  for (const [pc, writer] of [[0x2392, 0x2391], [0x2397, 0x2395],
      [0x239e, 0x239c], [0x23a3, 0x23a1], [0x23a8, 0x23a6], [0x23c4, 0x23c3]]) {
    requireAt(pc, flags[pc]?.length && flags[pc].every(([w]) => w === writer));
  }
  const indices = [];
  for (let a = 0; a < 256; ++a) {
    if (skipRoute(a) !== 0x23aa) continue;
    const slot = 0x23ad + (a & 15), target = 0x2300 + rom[slot];
    requireAt(slot, target === heads[a - 128] && readers[slot]?.includes(0x23ab));
    // The branch at $23C4 clears ACC, so only $23FA can select $23FE or
    // $23FF. Entering $23FA directly from $23AB skips the first increment.
    if (target === 0x23f5) indices.push((a + rom[0x23f7]) & 255);
  }
  requireAt(0x2401, indices.join() === "0,1,2,3,5");
  for (let n = 0; n < actions.length; ++n) {
    const slot = 0x2403 + n;
    requireAt(slot, !!readers[slot]?.includes(0x2401) === indices.includes(n));
  }
  return indices;
}
