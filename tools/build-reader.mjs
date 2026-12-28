import { checkSkipGraph } from "./skip-algorithms.mjs";
import { grammarEvidence } from "./grammar-evidence.mjs";
import { checkDiagnosticRows } from "./bound-algorithms.mjs";
import { checkDirectories, compareScientificStreams } from "./scientific-algorithms.mjs";
import { checkDeviceTables } from "./printer-algorithms.mjs";
import {
  checkKeyboardTables,
  compareContacts,
} from "./keyboard-algorithms.mjs";
import { checkLink, checkLinkTables } from "./link-algorithms.mjs";
import { checkPosition, checkPositionTables, positionAlgorithms } from "./position-algorithms.mjs";
import { checkSelection, selectionAlgorithms } from "./selection-algorithms.mjs";
import { checkReturn, returnAlgorithms } from "./return-algorithms.mjs";
import { checkFraction, fractionAlgorithms } from "./fraction-algorithms.mjs";
import { checkBootScan, checkOperandTables } from "./operand-algorithms.mjs";
import { checkDebugTables } from "./debug-algorithms.mjs";
import { checkCallTables } from "./call-algorithms.mjs";
// Build the instruction reader only after semantic replay and byte audit.
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { gunzipSync } from "node:zlib";
import { decode, describe, expandRows, hex, next, replay, segment } from "./reader.mjs";
import { checkBlockTables } from "./block-algorithms.mjs";
import { checkWaitTables } from "./wait-algorithms.mjs";
import { routes, checkAlgorithms, checkTailProducts } from "./reader-paths.mjs";
import { checkEditorTables } from "./editor-algorithms.mjs";
import { recordingLinks } from "./recording-links.mjs";
import { callerConditions } from "./decision-proofs.mjs";

const root = "build/semantic/";
const read = (file) => JSON.parse(readFileSync(file, "utf8"));
const requireThat = (ok, message) => {
  if (!ok) throw Error(message);
};
const keys = (obj) => Object.keys(obj).map(Number);
const sorted = (set) => [...set].sort((a, b) => a - b);
const digest = (data) => createHash("sha256").update(data).digest("hex");

// A sample starts at the selected label and ends at the matching hardware
// return, including nested work. Keep live-in masks distinct from writes,
// including same-value stores and stores to just one half of a byte.
function sample(steps, start, end, path) {
  const inputs = new Map(),
    writes = new Map(),
    commands = new Set();
  for (let j = start; j <= end; ++j) {
    const row = steps[j],
      type = row[2];
    if (type === 5) commands.add(row[7] * 256 + (row[3] & 255));
    for (let k = type < 3 ? 7 : type < 5 ? 9 : 10; k < row.length; k += 5) {
      const kind = row[k],
        a = row[k + 1],
        mask = row[k + 2];
      if (kind > 1) continue;
      const written = writes.get(a);
      if (kind === 1) {
        writes.set(a, [
          (written?.[0] || 0) | mask,
          written?.[1] ?? row[k + 3],
          row[k + 4],
        ]);
      } else {
        const needed = mask & ~(written?.[0] || 0);
        if (!needed) continue;
        const old = inputs.get(a);
        inputs.set(a, [
          (old?.[0] || 0) | needed,
          (old?.[1] || 0) | (row[k + 3] & needed),
        ]);
      }
    }
  }
  const flatten = (m) => sorted(m.keys()).map((a) => [a, ...m.get(a)]);
  return {
    path,
    start: start + 1,
    end: end + 1,
    before: steps[start][3],
    after: steps[end][4],
    exit: steps[end][0],
    resume: steps[end][1],
    inputs: flatten(inputs),
    writes: flatten(writes),
    commands: sorted(commands),
  };
}

function recordings(data, rom, code, flags, audit, verifyCondition) {
  const grammar = data.image === "trainer" ? grammarEvidence(data, rom) : null;
  const checkLinks = recordingLinks(data.image, data.paths);
  const visits = {},
    samples = {},
    outcomes = {},
    counts = {},
    prefixes = {},
    prefixCounts = {},
    prefixCalls = {},
    prefixOutcomes = {},
    traceSizes = new Map(audit.discoveries.map((r) => [r.id, r.ramKiB])),
    seen = new Set();
  let total = 0,
    prefixSteps = 0,
    keypad;
  const equivalents = new Set(["pad-same", "pad-ops", "pad-top"]);
  const letters = new Set();
  for (const [path, { file, sha256 }] of data.paths.entries()) {
    const bytes = readFileSync(root + file);
    requireThat(digest(bytes) === sha256, file + " checksum");
    const {
      steps,
      image,
      session,
      guide,
      keys: contacts,
    } = expandRows(JSON.parse(gunzipSync(bytes)));
    requireThat(
      data.image === image && data.paths[path].session === session,
      file,
    );
    const meta = data.paths[path];
    if (image === "trainer" && session === "pad-primary")
      keypad = { steps, keys: contacts };
    if (image === "trainer" && equivalents.delete(session)) {
      requireThat(keypad, "Missing keypad reference");
      compareContacts(
        keypad,
        { steps, keys: contacts },
        meta.example.substitute,
      );
    }
    if (image === "trainer" && session.startsWith("letter-")) {
      const byte = session.at(-1).toUpperCase().charCodeAt(0);
      const select = steps.find((row) => row[0] === 0x3504);
      requireThat(
        select?.[7] === 0x3506 + (byte & 15),
        "Unexpected letter tag",
      );
      letters.add(byte & 15);
    }
    if (meta.prefix) {
      // Re-execute every instruction. Keep these observed starts and table
      // reads apart from completed runs, outcomes and CALL/RET examples.
      const { reader, slot, target, step, end, table, guard, opcode } = meta.prefix;
      const selected = steps[step - 1];
      const { period, repeatStep } = meta.prefix;
      if (period !== undefined) {
        requireThat(period > 0 && repeatStep >= 1 && end === repeatStep + 2 * period,
          "Invalid period in " + session);
        for (let i = repeatStep - 1; i < end - period; i++) {
          const next = steps[i + period];
          requireThat(steps[i].length === next.length && steps[i].every((v,k) => v === next[k]),
            "Changed repeated step in " + session + " #" + (i + 1));
        }
      }
      // Only run multi-step predictions through the selected dispatch.
      // Other calls may not have returned by the recording boundary.
      const prediction = {
        0x3504: [0x3502, 1],
        0x3572: [0x3571, 1],
        0x35b8: [0x35b0, 5],
        0x3788: [0x3784, 3],
        0x37c8: [0x37c2, 4],
        0x3816: [0x380e, 5],
      }[reader];
      requireThat(
        steps.length === end &&
          selected[0] === reader &&
          selected[1] === target &&
          selected[2] === (table === undefined ? 3 : 4) &&
          selected[7] === slot &&
          selected[8] === (table ?? (target & 255)) &&
          (guard === undefined ? step < end :
            steps.at(-1)[1] === guard && rom[guard] === opcode),
        "Changed bounded ROM read or final fetch",
      );
      replay(
        steps,
        code,
        rom,
        (i, ram, d, writer) => {
          const row = steps[i];
          verifyCondition?.(row, ram, d);
          if (prediction && i === step - 1 - prediction[1]) {
            requireThat(d.pc === prediction[0], "Changed bounded caller");
            checkLink(steps, i, ram, (ok) =>
              requireThat(ok, "Wrong selector in " + session),
            );
          }
          function evidence(address, role) {
            const uses = (prefixes[address] ??= []);
            if (!uses.some((v) => v[0] === path && v[2] === role))
              uses.push([path, i + 1, role]);
          }
          if (!audit.hits[d.pc]) {
            evidence(d.pc, "instruction");
            const operand = next(d.pc, 1);
            if (d.fall !== operand && !(audit.roles[operand] & 2))
              evidence(operand, "operand");
            if (d.op === "call") {
              const targets = (prefixCalls[d.pc] ??= []);
              if (!targets.includes(row[1])) targets.push(row[1]);
            }
          }
          // A branch can retire in completed sessions yet take its other
          // exit only in a loop. Keep the actual writer and first step for
          // each recording without modifying either audit edge or count.
          if (["W1", "!W1", "W2"].includes(d.op) && !audit.edges[d.pc]?.includes(row[1])) {
            const bit = (row[3] >> (d.op === "W2" ? 9 : 8)) & 1;
            const witnesses = (prefixOutcomes[d.pc] ??= []);
            if (!witnesses.some(([p, , w, b]) => p === path && w === writer && b === bit))
              witnesses.push([path, i + 1, writer, bit]);
            evidence(d.pc, "outcome");
          }
          if (positionAlgorithms[d.pc] && (d.pc !== 0x3501 || i + 2 < steps.length)
              && (d.pc !== 0x394d || i + 1 < steps.length))
            checkPosition(steps, i, ram, (ok) => {
              requireThat(ok, "Bounded prediction at " + hex(d.pc) + " in " + session + " #" + (i + 1));
              prefixCounts[d.pc] = (prefixCounts[d.pc] || 0) + 1;
            });
          // The last retirement starts another copy. It has no recorded
          // return, so only verify its single-instruction effects.
          if (session.startsWith("route-") && returnAlgorithms[d.pc] && i + 1 < end)
            checkReturn(steps, i, ram, (ok) => {
              requireThat(ok, "Bounded RETURN at " + hex(d.pc) + " in " + session + " #" + (i + 1));
              prefixCounts[d.pc] = (prefixCounts[d.pc] || 0) + 1;
            }, 4096);
          // All 256 decrements finish before the loop at $3202.
          if (session === "switchprev-zero" && selectionAlgorithms[d.pc])
            checkSelection(steps, i, ram, (ok) => {
              requireThat(ok, "Bounded SWITCH at " + hex(d.pc) + " in " + session + " #" + (i + 1));
              prefixCounts[d.pc] = (prefixCounts[d.pc] || 0) + 1;
            }, 4096);
          // Check the nested column and digit reads even after the
          // selected lookup. Stop multi-step checks at a partial call.
          if (session.startsWith("tail-") && fractionAlgorithms[d.pc] && i + 12 < end)
            checkFraction(steps, i, ram, (ok) => {
              requireThat(ok, "Bounded arithmetic at " + hex(d.pc) + " in " + session + " #" + (i + 1));
              prefixCounts[d.pc] = (prefixCounts[d.pc] || 0) + 1;
            });
          if (
            (row[2] === 3 || row[2] === 4) &&
            !audit.readers[row[7]]?.includes(d.pc)
          ) {
            evidence(row[7], "table");
            evidence(d.pc, "reader");
          }
          if (d.pc === 0x3501)
            requireThat(
              ram[0x47] === 15 && row[1] === 0x3502 && row[4] >> 11 === 0,
              "Invalid PAGE entry",
            );
        },
        contacts,
        4096,
      );
      prefixSteps += end;
      checkLinks(path, steps, prefixes);
      continue;
    }
    const slots = Array(16);
    const pending = new Set();
    total += steps.length;
    const ramKiB = traceSizes.get(session);
    const changedCursor = grammar && session.startsWith("p12-grammar-") &&
      session.endsWith("-flip");
    if (changedCursor) requireThat(meta.example?.p12?.flipBit, "Missing payload fault");
    scientific.record(image, data.paths[path].name, steps);
    const algorithm = checkAlgorithms(image, steps, counts, ramKiB, rom);
    const tail = session === "entier-tail" && checkTailProducts(steps);
    if (session === "operand-name")
      checkBootScan(steps, rom, (ok) => requireThat(ok, "Changed grammar skip over the startup code"));
    replay(
      steps,
      code,
      rom,
      (i, ram, d, writer) => {
        const row = steps[i],
          pc = d.pc;
        verifyCondition?.(row, ram, d);
        if (changedCursor && (row[2] === 4 || pc === 0x164c)) grammar.record(steps, i, path);
        if (image === "trainer" && pc === 0x100) {
          slots.fill(null);
          pending.clear();
        }
        visits[pc] ??= [path, i + 1];
        if (flags[pc]) {
          const bit = (row[3] >> (d.op === "W2" ? 9 : 8)) & 1;
          const key = pc + "/" + writer + "/" + bit;
          if (!outcomes[key]) {
            requireThat(
              flags[pc].some(([w, b]) => w === writer && bit === b),
              file + " flag writer at " + hex(pc),
            );
            outcomes[key] = [path, i + 1];
          }
        }
        algorithm(i, ram);
        if (tail) tail(i, ram);
        const frame = slots[row[5]];
        if (
          frame &&
          (data.names[pc] || data.records[pc]) &&
          !seen.has(pc) &&
          !pending.has(pc)
        ) {
          frame.starts.push(i);
          pending.add(pc);
        }
        if (row[2] === 1) {
          // A wrap invalidates this slot. Never pair an overwritten return.
          const old = slots[row[6]];
          if (old) for (const j of old.starts) pending.delete(steps[j][0]);
          slots[row[6]] = { resume: d.fall, starts: [] };
        }
        if (row[2] === 2) {
          requireThat(frame?.resume === row[1], file + " return stack at " + i);
          for (const j of frame.starts) {
            const entry = steps[j][0];
            pending.delete(entry);
            seen.add(entry);
            samples[entry] = sample(steps, j, i, path);
          }
          slots[row[5]] = null;
        }
      },
      contacts,
      ramKiB === undefined ? undefined : ramKiB * 1024,
    );
    checkLinks(path, steps, prefixes);
    // Prefer the display of the result over the first prompt or echoed key.
    for (const [i, title] of guide)
      if (
        title === "Display result" &&
        ["add", "f-add"].includes(data.paths[path].name)
      )
        visits[steps[i][0]] = [path, i + 1];
  }
  if (data.image === "trainer") {
    requireThat(
      !equivalents.size && letters.size === 16,
      "Missing contact or letter control",
    );
    requireThat(
      prefixes[0x3501]?.length && prefixes[0x3515]?.length,
      "Missing overlap through the CALL operand",
    );
  }
  const bounded = keys(prefixes).filter(pc => prefixes[pc].some(r => r[2] === "instruction"));
  const expected = Object.keys(read("firmware/bounded-boundaries.json")[data.image])
    .map(address => parseInt(address, 16));
  requireThat(bounded.length === expected.length && expected.every(pc => bounded.includes(pc)),
    "Unreviewed or missing bounded instructions " + bounded.map(pc => hex(pc)).join(", "));
  return { visits, samples, outcomes, counts, total, prefixes, prefixSteps, prefixCounts,
           prefixCalls, prefixOutcomes, faultGrammar: grammar?.finish() };
}

// These observations come from the original catalog. The expanded audit
// includes additional inputs, so its counts must not be substituted here.
function checkCatalog(image) {
  const d = read(root + image + "/observations.json").details;
  function expect(pc, tag, expected) {
    const rows = d[pc][tag].map((row) => row.slice(0, 3));
    requireThat(
      JSON.stringify(rows) === JSON.stringify(expected),
      image + " " + hex(pc) + " " + tag,
    );
  }
  if (image === "p7") {
    // Each converted value passes these reads and writes once, then both format
    // branches. Totals grow with the catalog, so compare them with each other.
    const total = d[0x223f].R[0][2];
    const direct = d[0x2244].E[0][2];
    const wide = d[0x2249].E[0][2];
    requireThat(total > direct && direct > wide && wide > 0, "format branches not both taken");
    expect(0x223f, "R", [[45, 255, total]]);
    expect(0x2240, "W", [[36, 255, total]]);
    expect(0x2241, "R", [[28, 240, total]]);
    expect(0x2244, "E", [
      [0x2246, 0, direct],
      [0x22fa, 0, total - direct],
    ]);
    expect(0x2249, "E", [
      [0x224b, 0, wide],
      [0x2263, 0, direct - wide],
    ]);
  } else {
    // Five copies in each of 663 passes, exiting with A0 = 11.
    expect(0x594, "A", [[0, 0, 3315]]);
    requireThat(d[0x594].A[0][6] === 0, "nonzero copy bias");
    expect(
      0x595,
      "W",
      [11, 12, 13, 14, 15].map((a) => [a, 255, 663]),
    );
    expect(0x597, "W", [[25, 255, 3315]]);
    expect(0x59c, "F", [
      [0x59a, 0, 2652],
      [0x59a, 1, 663],
    ]);
    expect(0x5a0, "F", [[0x59f, 1, 663]]);
  }
}

function build(image) {
  checkCatalog(image);
  const data = read(root + image + ".json");
  const audit = read("build/firmware-audit/" + image + ".json");
  const effects = read("build/firmware-audit/" + image + "/effects.json");
  const { starts } = read("build/asm/" + image + ".map.json");
  const rom = Buffer.from(audit.rom, "hex");
  if (image === "trainer") checkEditorTables(rom);
  if (image === "trainer") checkCallTables(rom);
  if (image === "trainer") checkDebugTables(rom);
  checkDeviceTables(image, rom);
  checkDirectories(image, rom, audit);
  if (image === "trainer") checkDiagnosticRows(rom, audit);
  checkKeyboardTables(image, rom, audit);
  if (image === "trainer") {
    checkLinkTables(rom);
    checkBlockTables(rom);
    checkWaitTables(rom, audit);
    checkPositionTables(rom);
    checkOperandTables(rom);
  }
  requireThat(
    data.research === audit.revision &&
      data.mask === audit.mask &&
      digest(
        Buffer.concat([rom, Buffer.from(Array.from(audit.mask, Number))]),
      ) === data.sha256 &&
      JSON.stringify(effects.runs) === JSON.stringify(audit.runs),
    "Source/audit mismatch",
  );
  const code = {},
    lines = {},
    incoming = {},
    dispatch = {},
    origins = {};
  const files = Object.values(data.files).map((text) => text.split("\n"));
  const at = (pc) => {
    const [f, n] = data.loc[pc];
    return files[f][n - 1].trim();
  };
  for (const pc of keys(starts)) {
    const d = (code[pc] = decode(pc, rom, starts[pc]));
    requireThat(at(pc) === audit.source[pc][2], "Stale source " + hex(pc));
    const { line, note, tests } = describe(
      d,
      at(pc).split(";")[0].trim().split(/\s+/)[1],
    );
    const entry = (lines[pc] = { line, fall: d.fall, op: d.op });
    if (["W1", "!W1", "W2"].includes(d.op)) entry.taken = d.addr;
    if (note) entry.note = note;
    if (tests) entry.tests = tests;
    const edges = new Set(audit.edges[pc] || []);
    if (["W1", "!W1", "W2", "jump"].includes(d.op)) edges.add(d.addr);
    if (!["jump", "return", "call", "dispatch"].includes(d.op))
      edges.add(d.fall);
    if (d.op === "call") {
      // The bank is latched. Preserve the alternatives independently of
      // measured edges. The continuation is not evidence that the call returns.
      entry.banks = [d.addr, d.addr + 8192];
      for (const target of entry.banks)
        if (audit.static[target]?.includes(pc)) edges.add(target);
    }
    entry.targets = sorted(edges);
    if (audit.edges[pc]) entry.observed = audit.edges[pc];
    for (const dest of edges) (incoming[dest] ??= []).push(pc);
    if (audit.hits[pc]) {
      entry.hits = audit.hits[pc];
      entry.run = audit.witness[pc][1];
    }
    if (starts[pc] === 2) origins[(pc & 0x3f00) | ((pc + 1) & 255)] = pc;
  }
  for (const [slot, readers] of Object.entries(audit.readers)) {
    for (const pc of readers) {
      const d = code[pc],
        offset = +slot & 255;
      if (d.op === "dispatch") {
        const dest = d.value * 256 + rom[slot];
        requireThat(
          audit.edges[pc].includes(dest),
          "Dispatch mismatch at " + hex(pc),
        );
        (dispatch[pc] ??= []).push([(offset - d.fall) & 255, +slot, dest]);
      } else {
        requireThat(d.op === "table", "Unexpected reader " + hex(pc));
        (dispatch[pc] ??= []).push([offset, +slot, rom[slot]]);
      }
    }
  }
  for (const pc of keys(effects.flags)) {
    requireThat(
      effects.flags[pc].reduce((n, r) => n + r[2], 0) === audit.hits[pc],
      "Lost branch",
    );
    for (const [writer] of effects.flags[pc])
      requireThat(
        writer === 16384 || lines[writer]?.tests,
        "Flag producer " + hex(writer),
      );
  }
  for (const pc of keys(audit.hits)) {
    requireThat(code[pc], "Undecoded PC " + hex(pc));
    if (["W1", "!W1", "W2"].includes(code[pc].op))
      requireThat(effects.flags[pc], "Unexplained branch " + hex(pc));
  }
  for (const meta of read(
    "build/firmware-audit/" + image + "/recordings.json",
  )) {
    const run = audit.discoveries.find((r) => r.id === meta.session);
    if (meta.prefix) {
      const stamp = audit.prefixes?.find((p) => p.name === meta.session);
      requireThat(
        !run &&
          !audit.runs.includes(meta.session) &&
          stamp &&
          Object.entries(meta.prefix).every(([k, v]) => stamp[k] === v),
        "Missing or mixed bounded recording",
      );
    } else {
      requireThat(
        run && run.retired === meta.auditSteps,
        "Missing audit recording",
      );
    }
    data.paths = data.paths.filter((p) => p.session !== meta.session);
    data.paths.push(meta);
  }
  if (image === "trainer") checkSkipGraph(rom, incoming, effects.flags, audit.readers);
  const conditions = image === "trainer"
    ? callerConditions(rom, code, lines, incoming, effects)
    : {};
  const checked = recordings(data, rom, code, effects.flags, audit, conditions.verify);
  const links = routes(image, code, checked, audit);
  const heads = {}, skippedActions = {};
  for (const [name, run] of Object.entries(data.interpreter.runs)) {
    for (const [step, reader, slot, value, use, offset, target] of run.skippedActions)
      skippedActions[slot] ??= {name, step, reader, value, use, offset, target};
    for (const [
      step,
      reader,
      slot,
      value,
      use,
      meaning,
      operand,
    ] of run.descriptors)
      heads[slot] ??= { name, step, reader, value, use, meaning, operand };
  }
  for (const pc of keys(heads)) {
    const target = heads[pc].operand?.[6];
    if (target === undefined) continue;
    requireThat(heads[target], "Missing grammar destination");
    (heads[target].callers ??= []).push(pc);
  }
  const segments = {};
  for (const pc of keys(lines)) {
    if (data.names[pc] || data.records[pc]) segments[pc] = segment(code, pc);
  }
  data.reader = {
    segments,
    lines,
    incoming,
    dispatch,
    origins,
    links,
    heads,
    skippedActions,
    readers: audit.readers,
    flags: effects.flags,
    conditions: conditions.claims || {},
    access: effects.access,
    runs: audit.runs,
    ...checked,
  };
  console.log(
    image,
    keys(lines).length,
    "instructions,",
    keys(effects.flags).length,
    "branch sites,",
    keys(checked.samples).length,
    "return samples,",
    checked.total,
    "checked steps",
    checked.counts,
  );
  return data;
}

const scientific = compareScientificStreams();
const images = ["p7", "trainer"].map(build);
scientific.verify();
for (const data of images) {
  const other = images.find((x) => x !== data);
  for (const [pc, route] of Object.entries(data.reader.links))
    if (route.peer !== undefined)
      requireThat(
        other.reader.links[route.peer]?.peer === +pc,
        "Asymmetric comparison " + pc,
      );
  writeFileSync(root + data.image + ".json", JSON.stringify(data) + "\n");
}
