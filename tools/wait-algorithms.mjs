// Distinguish the saved hardware return from a table-driven continuation.
// The ordinary callers below wait in states 0…2. Loading a damaged block
// can change the state without changing the saved hardware return words.
const destinations = [0x15fa, 0x15fa, 0x15fd, 0x15f9];
const calls = new Map([
  [0x20fc, [0, 1]],
  [0x2386, [0]],
  [0x25a3, [0, 1]],
  [0x2908, [2]],
]);

export function checkWaitTables(rom, audit) {
  for (const [site, expected] of [
    [0x2293, [...calls.keys()]],
    [0x15f9, [0x1114, 0x2296]],
    [0x2296, Array.from(calls.keys(), (pc) => pc + 2)],
  ]) {
    const observed = site === 0x2293 ? audit.static[site] : audit.edges[site];
    if (
      observed?.length !== expected.length ||
      expected.some((x) => !observed.includes(x))
    )
      throw Error("Check keyboard callers at $" + site.toString(16));
  }
  for (const [site, expected] of [
    [0x0f18, [0x30, 0x15, 0xf0]],
    [0x0f52, [0x24, 49, 0x30, 15, 0x5b, 0x5b, 7, 0x60, 7]],
    [0x1110, [0x25, 96, 0x0f, 16, 0x3b]],
    [0x15f0, [0x24, 49, 0x30, 0x15, ...destinations.map((x) => x & 255)]],
    [0x15f9, [0x3b, 0x30, 0x25, 0xa5, 0x30, 0x29, 0x0a]],
    [0x2293, [0x31, 0x0f, 16, 0x3b]],
    ...Array.from(calls.keys(), (pc) => [pc, [0x02, 0x93]]),
  ]) {
    if (expected.some((v, i) => rom[i + site] !== v))
      throw Error("Keyboard continuation changed at $" + site.toString(16));
  }
}

// When the page bytes differ the ROM subtracts them in the reverse
// order and uses the LOW carry. Equal pages use a full offset borrow.
export function beforeCursor(left, right) {
  const page = left >> 8,
    limit = right >> 8;
  return page === limit ? left < right : (page & 15) <= (limit & 15);
}

// Recover the writer of the hardware slot used by a RET. Intervening
// CALLs to the same slot supersede earlier words, even on stack wrap.
export function savedCall(steps, i) {
  const slot = steps[i][5];
  for (let j = i - 1; j >= 0; --j) {
    const r = steps[j];
    if (r[2] === 1 && r[6] === slot) return r[0];
    if (r[2] === 2 && r[5] === slot) break;
  }
  throw Error("No saved return for slot " + slot + " at step " + (i + 1));
}

function loadedFieldState(steps, i) {
  for (let j = i - 1; j >= 0; --j) {
    const r = steps[j];
    if (r.length >= 12 && r.at(-5) === 1 && r.at(-4) === 49)
      return r[0] === 0x15a5 && r.at(-1) === 3;
  }
  return false;
}

export const waitAlgorithms = {
  0x0f52:
    "for a translated character above $1F\n  states 0 and 1 reject it if low(pointer_flag) ≠ 0\n  states 2 and 4 report 0032 (4 after a changed block)\n  state 3 always accepts it\non acceptance write BF to key_code and dispatch on state",
  0x0f99:
    "if low(interpreter_state) < 2 report 0016\notherwise announce the selected command\nRUN and D-RUN start again in state 2\nEXEC, TRACE and DEBUG change numeric_mode and resume polling",
  0x1100:
    "if BE = 3 clear console_mode and call keyboard_poll\n  on return BF holds the translated character\notherwise read BF at pointer_2, saving A7 in B0\nadvance pointer_2 across a page if needed",
  0x1112:
    "save operand PC $1113 (resume at $1114) and enter keyboard_poll\naccepted input in state 3 returns via $15F9\nRUN, D-RUN, EDIT and TRAN start other work and can leave this return pending",
  0x15f0:
    "read interpreter_state into ACC\n0, 1 → jump via $15FA to $25A5 for source input\n2 → jump via $15FD to $290A for the next execution byte\n3 → return via $15F9 to the field reader",
  0x15f9:
    "pop the saved operand PC, increment its low byte and restore the bank\n$1114 → pop again to reach the field scan\n$2296 → pop again to reach the caller in П9\nTAPE can restore state three without a field call",
  0x20fc:
    "only states 0 and 1 reach this call after a workspace failure\nconsole_mode ← 0, pointer_flag ← 1 already stored\nsave $20FD for a return to $20FE and call poll_keyboard_across_banks\nDISPLAY reports 0025 while the flag stays set",
  0x2294:
    "BANK has selected П10\nsave $2295 for a return to $2296 then poll at $0F10\nsource and execution states resume by dispatch\na changed state in a TAPE payload can select RET instead",
  0x2296:
    "pop the word below the cross-bank return\n$20FE → restart RUN after the workspace failure\n$2388 → read a grammar byte\n$25A5 → select the input source\n$290A → fetch an execution code",
  0x2600:
    "if pointer_2 ≠ pointer_14 save pointer_15 in A3:A4\n  use pointer_15 to move the suffix backwards, one byte higher\n  restore the saved cursor\nadvance the end pointer before testing the page",
  0x2614:
    "if pages equal stop when offset_15 < offset_2\nelse stop when low(page_2) ≥ low(page_15)\notherwise copy RAM[pointer_15] one byte higher and retreat the cursor\npage $10 compares as zero against page $0D",
  0x2633:
    "if the updated end page equals $0E report TOO BIG\nelse write BF at pointer_2 even if the page has reached $0F\nneither a shift nor the end increment is rolled back",
  0x3d30:
    "interpreter_state ← 3\nsaved_console_mode ← console_mode\nselect П10 and call read_typed_field\nread another field for each remaining array item",
  0x3d45:
    "restore console_mode from saved_console_mode\nclear runtime_mode and enter state 2\nif execution_code = $96 resume selection, else compare precedence",
};

export function checkWait(steps, i, ram, check, capacity) {
  const at = (n) => steps[i + n],
    row = at(0),
    pc = row[0],
    acc = row[3] & 255,
    state = ram[0x31];
  const dest = (n) => at(n)[1];
  const pointer = (n) => ram[0x66 + 2 * n] * 256 + ram[0x67 + 2 * n];
  const written = (n, address, v) =>
    at(n).at(-5) === (address < capacity ? 1 : 3) &&
    at(n).at(-4) === address &&
    at(n).at(-1) === v;
  const find = (address, start = 1) => {
    for (let n = start; n < start + 64; n++)
      if (at(n)?.[0] === address) return n;
    throw Error(
      "Missing keyboard path $" +
        address.toString(16) +
        " after step " +
        (i + 1),
    );
  };
  switch (pc) {
    case 0x0f52: {
      const expected = [0x5b, 0x5b, 7, 0x60, 7][state];
      check(
        !acc &&
          ram[47] > 31 &&
          at(1)[7] === 0xf56 + state &&
          dest(1) === 0xf00 + expected,
      );
      if (state === 2 || state === 4) {
        check(at(6)[0] === 0x0f0c && dest(6) === 0x0d82 && (at(6)[3] & 255) === 0x1a);
        return;
      }
      const reject = state !== 3 && !!(ram[0x5e] & 15);
      if (state !== 3) check(dest(4) === (reject ? 0xf0a : 0xf60));
      if (!reject) {
        const n = state === 3 ? 3 : 6;
        check(written(n, 0x50, ram[47]) && dest(n + 1) === 0xf18);
      }
      return;
    }
    case 0x0f99: {
      const cmd = ram[47];
      check(
        !acc &&
          cmd >= 3 &&
          cmd <= 7 &&
          dest(2) === ((state & 15) < 2 ? 0xf1b : 0xf9e),
      );
      if ((state & 15) >= 2) check(dest(4) === 0xd89);
      return;
    }
    case 0x1100:
      check(!acc && dest(2) === (ram[46] === 3 ? 0x1110 : 0x1105));
      if (ram[46] === 3) check(written(3, 0x60, 0) && dest(4) === 0xf10);
      else {
        check(written(4, 32, ram[31]) && dest(6) === 0x2231);
        const j = find(0x110b, 7);
        check(written(j, 31, ram[31]) && dest(j + 2) === 0x2000);
      }
      return;
    case 0x1112:
      check(
        !acc &&
          ram[46] === 3 &&
          state === 3 &&
          !ram[0x60] &&
          row[2] === 1 &&
          dest(0) === 0xf10 &&
          row[6] === ((row[5] + 1) & 15),
      );
      return;
    case 0x15f0: {
      check(
        !acc &&
          row.at(-4) === 49 &&
          at(1)[7] === 0x15f4 + state &&
          dest(1) === destinations[state],
      );
      if (state !== 3)
        check(
          at(2)[2] === 3 &&
            dest(2) === (state === 2 ? 0x290a : 0x25a5) &&
            at(2)[6] === row[5],
        );
      return;
    }
    case 0x15f9: {
      const call = savedCall(steps, i);
      check(
        !acc &&
          state === 3 &&
          at(-1)[7] === 0x15f7 &&
          (call === 0x1112 ||
            (call === 0x2294 && loadedFieldState(steps, i))) &&
          dest(0) === call + 2 &&
          row[2] === 2 &&
          at(1)[2] === 2 &&
          at(1)[6] === ((row[5] - 2) & 15),
      );
      return;
    }
    case 0x20fc:
      check(
        !acc &&
          state < 2 &&
          !ram[96] &&
          ram[94] === 1 &&
          dest(0) === 0x2293 &&
          dest(2) === 0xf10,
      );
      return;
    case 0x2294:
      check(
        !acc &&
          at(-2)[2] === 1 &&
          calls.has(at(-2)[0]) &&
          (calls.get(at(-2)[0]).includes(state) ||
            (state === 3 && loadedFieldState(steps, i))) &&
          at(-1)[0] === 0x2293 &&
          !(row[3] & 1024) &&
          row[2] === 1 &&
          dest(0) === 0xf10 &&
          row[6] === ((at(-2)[5] + 2) & 15),
      );
      return;
    case 0x2296: {
      const call = savedCall(steps, i);
      check(
        !acc &&
          state === 3 &&
          at(-1)[0] === 0x15f9 &&
          row[2] === 2 &&
          calls.has(call) &&
          dest(0) === call + 2 &&
          row[6] === ((row[5] - 1) & 15),
      );
      return;
    }
    case 0x2600: {
      const equal = pointer(2) === pointer(14);
      const n = find(0x2604);
      check(!acc && dest(n) === (equal ? 0x262f : 0x2606));
      if (!equal)
        check(
          written(n + 2, 27, ram[0x84]) &&
            written(n + 4, 28, ram[0x85]) &&
            dest(n + 6) === 0x20a2,
        );
      return;
    }
    case 0x2614: {
      const p = pointer(15),
        q = pointer(2),
        done = beforeCursor(p, q);
      check(!!(row[3] & 256) === done && dest(0) === (done ? 0x2629 : 0x2616));
      if (done) check(written(2, 0x84, ram[27]) && written(4, 0x85, ram[28]));
      else {
        const n = find(0x223f);
        check(written(n, (p + 1) & 65535, p < capacity ? ram[p] : 0));
      }
      return;
    }
    case 0x2633: {
      const full = ram[0x82] === 14;
      check(!acc && dest(2) === (full ? 0x2639 : 0x263b));
      if (full) check(dest(3) === 0x20ed);
      else check(written(find(0x223f), pointer(2), ram[47]));
      return;
    }
    case 0x3d30:
      check(
        acc === 3 &&
          written(0, 49, 3) &&
          at(1).at(-4) === 96 &&
          written(2, 0x3e, ram[96]) &&
          dest(4) === 0x1131 &&
          !(at(4)[3] & 1024),
      );
      return;
    case 0x3d45:
      check(
        !acc &&
          state === 3 &&
          written(1, 96, ram[0x3e]) &&
          written(2, 0x5c, 0) &&
          written(4, 49, 2) &&
          (ram[0x40] === 0x96
            ? dest(7) === 0x3d07
            : dest(7) === 0x3d54 && dest(8) === 0x3d28),
      );
      return;
  }
}
