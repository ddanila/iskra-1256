// A caller argument is separate from coverage. Refuse to publish it if a
// new edge, alias, or retirement contradicts the premises below.
import { hex, next } from "./reader.mjs";

function requireAt(ok, pc, why) {
  if (!ok) throw Error("Caller condition at " + hex(pc) + " · " + why);
}

function bytes(rom, pc, text) {
  for (const pair of text.match(/../g)) {
    requireAt(rom[pc] === parseInt(pair, 16), pc, "instruction changed");
    pc = next(pc, 1);
  }
}

function same(items, expected) {
  return (
    items.length === expected.length && expected.every((x) => items.includes(x))
  );
}

function closure(seeds, neighbours) {
  const result = new Set(seeds);
  for (const pc of result) for (const to of neighbours(pc)) result.add(to);
  return result;
}

// Follow calls as continuations. Check every possible callee in the
// reviewed graph separately for writes to the low digits being tracked.
function quotientModes(rom, code, lines, access) {
  const callers = {},
    from = {},
    flow = {};
  for (const [key, line] of Object.entries(lines)) {
    const pc = Number(key);
    flow[pc] =
      line.op === "return"
        ? []
        : line.op === "call"
          ? [line.fall]
          : line.targets;
    if (line.op === "call")
      for (const to of line.targets) (callers[to] ??= []).push(pc);
    for (const to of flow[pc]) (from[to] ??= []).push(pc);
  }
  const live = closure([0x6c9], (pc) => from[pc] ?? []);
  const roots = [...live].filter((pc) => !from[pc]);
  requireAt(same(roots, [0x05f, 0x847]), 0x6c9, "new arithmetic entry");
  const entryCalls = [...live].flatMap((pc) => callers[pc] ?? []);
  requireAt(
    same(
      entryCalls,
      [0x082f, 0x0836, 0x0844, 0x085e, 0x32fb, 0x3a4d, 0x3ada, 0x3fe5],
    ),
    0x6c9,
    "review the arithmetic callers",
  );
  const calls = (pc) => (code[pc].op === "call" ? lines[pc].targets : []);
  const helpers = closure([...live].flatMap(calls), (pc) => [
    ...flow[pc],
    ...calls(pc),
  ]);
  const writers = new Set([
    0x005f, 0x0060, 0x0096, 0x009e, 0x020a, 0x0250, 0x028c, 0x028e, 0x02df,
    0x04c6, 0x05c4, 0x05c7, 0x0850,
  ]);
  const changes = (addr, mask) => (addr === 27 || addr === 29) && mask & 15;
  for (const pc of [...live, ...helpers]) {
    const d = code[pc];
    const direct = d.op === "store" && !d.indirect && changes(d.addr, d.mask);
    const writes = (access[pc] ?? []).some(
      ([rw, addr, mask]) => rw === "W" && changes(addr, mask),
    );
    requireAt(
      !helpers.has(pc) || !live.has(pc),
      pc,
      "recursive arithmetic helper",
    );
    if (direct || writes)
      requireAt(writers.has(pc), pc, "unmodelled A3 or A5 write");
    if (d.op === "call")
      requireAt(calls(pc).length === 1, pc, "check the bank");
  }

  // The stores and the operations feeding them. ST, PAGE, DISPATCH and
  // conditional branches leave ACC zero. CALL, RET and JMP preserve it.
  for (const [pc, signature] of [
    [0x005f, "d5d3"],
    [0x0094, "01f3d5220995d22cf292d5923002"],
    [0x00ce, "22076c2307f03b"],
    [0x00f2, "30020a"],
    [0x0209, "6cd3"],
    [0x0231, "953003"],
    [0x024e, "f66dd5"],
    [0x026f, "e4532d0b2fdd"],
    [0x027d, "e42fdd"],
    [0x0284, "2e8a2280f66e2307d56dd3"],
    [0x02db, "07552209d52f0a"],
    [0x04c5, "b55d"],
    [0x05bf, "2cc26c2306d300ced5"],
    [0x06c7, "f2532edb"],
    [0x0726, "b058b06c21072c253b"],
    [0x0755, "f181f0822f5cb8f9b05cb15cb021072c5b3b"],
    [0x07d6, "c4933007"],
    [0x082f, "0332"],
    [0x0836, "0302"],
    [0x084d, "2e5d6fd3"],
  ])
    bytes(rom, pc, signature);

  const states = [],
    queue = [];
  function add(pc, m, b) {
    if (!live.has(pc)) return;
    const table = (states[pc] ??= new Uint8Array(256));
    const key = (m << 4) | b;
    if (!table[key]) {
      table[key] = 1;
      queue.push([pc, m, b]);
    }
  }
  // m = A3.low, b = A5.low. Both public entries overwrite m before it
  // can matter. The two product calls can also enter the middle of the
  // graph. In particular a returning diagnostic may have reused A5.
  const digits = Array.from({ length: 16 }, (_, i) => i);
  for (const m of digits)
    for (const b of digits) {
      for (const pc of roots) add(pc, m, b);
      if (productEntry(m, b)) for (const pc of [0x302, 0x332]) add(pc, m, b);
    }
  for (const [pc, m, b] of queue) {
    const each = (modes, ops) => {
      for (const to of flow[pc])
        for (const x of modes) for (const y of ops) add(to, x, y);
    };
    const mode = (...choices) => each(choices, [b]);
    const op = (...choices) => each([m], choices);
    function select(index) {
      const slot = next(pc, index + 2);
      const to = (rom[next(pc, 1)] << 8) | rom[slot];
      requireAt(
        flow[pc].includes(to),
        pc,
        "new indexed transfer to " + hex(to),
      );
      add(to, m, b);
    }
    switch (pc) {
      case 0x005f:
      case 0x0096:
        op(...digits);
        break;
      case 0x0060:
        mode(0);
        break;
      case 0x009b:
        add(b >= 7 ? 0x009d : 0x00f2, m, b);
        break;
      case 0x009e:
        op((b + 9) & 15);
        break;
      case 0x00a0:
      case 0x0232:
        select(b);
        break;
      case 0x020a:
        // Only indices 7 and 8 can arrive through ADDK 1 at $0209.
        if (b === 7 || b === 8) mode(0, 1);
        else mode(0);
        break;
      case 0x0250:
        op(2);
        break;
      case 0x028c:
        op(7, 10);
        break;
      case 0x028e:
        mode(2);
        break;
      case 0x02df:
        op(9);
        break;
      case 0x04c6:
        op((b + 2) & 15);
        break;
      case 0x05c4:
        mode(6, 7);
        break;
      case 0x05c7:
        op(0);
        break;
      case 0x07d8:
        select(m);
        break;
      case 0x0850:
        mode(4);
        break;
      default:
        each([m], [b]);
    }
  }
  for (const pc of [0x0686, 0x06c9]) {
    const v = states[pc];
    requireAt(
      v && v[6] && v.reduce((x, y) => x + y) === 1,
      pc,
      "other quotient mode or operation",
    );
  }
  return { states, helpers, writers };
}
function productEntry(mode, op) {
  return (
    mode === 0 ||
    mode === 4 ||
    mode === 12 ||
    mode === 14 ||
    (mode === 2 && op === 1)
  );
}

export function callerConditions(
  rom,
  code,
  lines,
  incoming,
  { flags, access },
) {
  const { states, helpers, writers } = quotientModes(rom, code, lines, access);
  const claims = {};
  function argument(pc, writer, bit, title, scope, reason, points) {
    requireAt(
      flags[pc]?.length === 1 &&
        flags[pc][0][0] === writer &&
        flags[pc][0][1] === bit,
      pc,
      "changed flag evidence",
    );
    const line = lines[pc],
      dest = bit !== Number(line.op === "!W1") ? line.taken : line.fall;
    requireAt(
      same(line.observed, [dest]) && points.every((x) => lines[x]),
      pc,
      "check paths",
    );
    claims[pc] = { writer, bit, dest, title, scope, reason, points };
  }
  function only(pc, ...from) {
    requireAt(same(incoming[pc] || [], from), pc, "new predecessor");
  }
  function chain(...pcs) {
    for (let i = 1; i < pcs.length; i++) only(pcs[i], pcs[i - 1]);
  }

  bytes(rom, 0x025b, "f100ce0594");
  bytes(rom, 0x0592, "b058b9f8b158817021072c92b0b02daa");
  chain(0x025b, 0x025c);
  only(0x025e, 0x00d4);
  only(0x0594, 0x025e, 0x0593);
  chain(
    0x0594,
    0x0595,
    0x0596,
    0x0597,
    0x0598,
    0x0599,
    0x059a,
    0x059c,
    0x059e,
    0x059f,
    0x05a0,
  );
  chain(0x059c, 0x0592, 0x0593);
  for (let b = 0; b <= 255; b++) {
    let dst = (0 | 7) + 1 + 7;
    while (((b - dst) & 7) !== 0) --dst;
    requireAt(dst === (8 | (b & 7)) && 2 * dst >= 16, 0x5a0, "copy boundary");
  }
  argument(
    0x05a0,
    0x059f,
    1,
    "The destination stays in the second group",
    "The copy starts at $025E with A0 = $0F. The loop can re-enter from $0593.",
    "Stop on the first A0 with the same low three bits as B1. The eight possible stops run from $0F down to $08. The branch at $059C clears ACC. Adding A0 twice always carries through bit three.",
    [0x025b, 0x00ce, 0x025e, 0x0594, 0x059c, 0x059f],
  );

  argument(
    0x06c9,
    0x06c8,
    1,
    "Operation six reaches the split with mode zero",
    "Reviewed calls and dispatch targets with preserved register digits in the helpers. Product callers supply modes 0, 4, 12 or 14, or mode 2 with operation 1. Check these limits before applying this to another entry.",
    "Trace both low digits through the arithmetic loop. Only A3 = 0 and A5 = 6 in those digits reach $0686. The pair survives to $06C7. ST clears ACC, so subtracting the low digit of A3 cannot borrow. The other exit is the candidate for the П7 INT comparison.",
    [0x009b, 0x020a, 0x0232, 0x04c6, 0x0686, 0x07d8, 0x082f, 0x0836],
  );

  bytes(rom, 0x08bc, "2de0532ed9826c217f2dd0");
  bytes(rom, 0x08d0, "93682ec7");
  chain(
    0x08bc,
    0x08be,
    0x08bf,
    0x08c1,
    0x08c2,
    0x08c3,
    0x08c5,
    0x08d0,
    0x08d1,
    0x08d2,
  );
  argument(
    0x08d2,
    0x08d1,
    1,
    "Mode zero has already left",
    "The sole incoming path to $08D0 runs through $08BF and $08C5.",
    "$08BE subtracts A3.low from zero. Only a borrow continues to $08C1. No instruction changes the digit before $08D0 adds it to zero. Subtracting one from any digit in 1…15 sets W2.",
    [0x08be, 0x08bf, 0x08c5, 0x08d0, 0x08d1],
  );

  bytes(rom, 0x2549, "8f23d0c02443f0b023ea2edfb0b0f0b0b0b0b0b08025432edf");
  chain(
    0x2521,
    0x2549,
    0x254a,
    0x254c,
    0x254d,
    0x254f,
    0x2550,
    0x2551,
    0x2553,
    0x2555,
    0x2556,
    0x2557,
    0x2558,
    0x2559,
    0x255a,
    0x255b,
    0x255c,
    0x255d,
    0x255e,
    0x2560,
  );
  for (let x = 0; x < 256; x++)
    for (let digit = 0; digit < 10; digit++) {
      if (x + 0xea >= 256) continue;
      requireAt(5 * (2 * x) + digit <= 219, 0x2560, "decimal bound");
    }
  argument(
    0x2560,
    0x255d,
    0,
    "The new decimal prefix is at most 219",
    "The count action at $2521 receives a character $30…$39 in BF.",
    "The earlier carry test rejects every prefix from 22 up. The largest surviving sum is five copies of 2 × 21, plus nine. The store to $43 leaves the carry from that last addition intact.",
    [0x2521, 0x2549, 0x2553, 0x2557, 0x255d, 0x255e],
  );

  bytes(rom, 0x20a2, "006eb9f8b05cb15cb9f83b");
  bytes(rom, 0x20b7, "234200a23b");
  bytes(rom, 0x36ca, "00b72c51");
  chain(0x20a9, 0x20aa, 0x20ab, 0x20ac, 0x20bb, 0x36cc);
  argument(
    0x36cc,
    0x20aa,
    0,
    "The last byte copy leaves W1 clear",
    "The return from copying pointer four into two uses $20AC and $20BB.",
    "The increment at $20A9 writes back and clears ACC. Adding one byte to zero cannot carry through bit three. The store and both returns preserve W1. DEBUG reaches the comparison separately through $36C8.",
    [0x36ca, 0x20b7, 0x20a9, 0x20aa, 0x20ac, 0x20bb, 0x36c8],
  );

  const helper = new Uint8Array(16384);
  for (const pc of helpers) helper[pc] = 1;
  function verify(row, ram, d) {
    const pc = d.pc;
    const table = states[pc];
    const m = ram[27] & 15,
      b = ram[29] & 15,
      a = row[3] & 255;
    if (table && !table[(m << 4) | b])
      requireAt(false, pc, "mode " + m + " and operation " + b);
    if (
      (table || helper[pc]) &&
      (d.writeBack || (d.indirect && d.op === "store"))
    ) {
      const addr = row.at(-4),
        mask = row.at(-3);
      if ((addr === 27 || addr === 29) && mask & 15)
        requireAt(
          writers.has(pc),
          pc,
          "register overwritten by an indirect store",
        );
    }
    if (pc === 0x082f || pc === 0x0836)
      requireAt(productEntry(m, b), pc, "review product call");
    if (pc === 0x00a0 || pc === 0x0232)
      requireAt(a === b, pc, "operation index");
    if (pc === 0x07d8) requireAt(a === m, pc, "mode index");
    if (pc === 0x059e)
      requireAt(ram[24] === (8 | (ram[33] & 7)), pc, "last copy");
    if (pc === 0x08d0) requireAt(m !== 0, pc, "zero mode arrived");
    if (pc === 0x2549)
      requireAt(ram[47] >= 0x30 && ram[47] <= 0x39, pc, "nondecimal BF");
    if (pc === 0x255d)
      requireAt(a <= 210 && ram[32] <= 9, pc, "count or digit");
    if (pc === 0x20aa) requireAt(a === 0, pc, "nonzero addend");
    const c = claims[pc];
    if (c) requireAt(row[1] === c.dest, pc, "unexpected successor");
  }
  return { claims, verify };
}
