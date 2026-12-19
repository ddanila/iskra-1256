// The same status digit has different meanings after a poll and a write.
// Inspect the reply at IO. Predict subsequent stores, branches and commands.
export function checkDeviceTables(image, rom) {
  function expect(pc, data) {
    if (data.some((x, k) => rom[pc + k] !== x))
      throw Error("Device table changed at $" + pc.toString(16));
  }
  if (image === "p7") {
    // The remaining matching bytes at +3 through +7 are suggestive.
    // The 015-30 contract defines only 0, 1 and 2.
    expect(0x312c, [0x30, 0x31, 0x36, 0x23, 0x40]);
    expect(0x314d, [0x30, 0x31, 0x36, 0x40, 0x40]);
    expect(0x3136, [0x31, 0x13, 0xc5]);
  } else {
    expect(0xc26, [0x30, 12, 0x3b, 0x24, 0x2b]);
    expect(0x1fcb, [0x30, 0x1f, 0xd0, 0xfd, 0xdf]);
    expect(0x100c, [0x30, 16, 0x20, 0xc6, 0xc6, 0xe2, 0xf5, 0xf5]);
    expect(0x1014, [0x6f, 0x6e, 0x6c, 0x6c, 0x6c, 0x23, 0x13, 0x0d, 0x82]);
    expect(0xbd5, [0x7c]);
    expect(0xb1f, [0x52]);
    expect(
      0xa52,
      Array.from("DEBUGSUPPRES", (c) => c.charCodeAt(0)),
    );
  }
}

export const standardPrinter = {
  0x11ac:
    "select the device held in OUT with command zero\nA3.low ← reply.low\nif no reply report 43\nif reply.low ≠ 2 report 44\nelse return",
  0x1e58:
    "status ← poll the console with command four\nif no reply call error 42\nif status.low = 1 repeat the poll\nif status.low ≠ 2 call error 42\nelse send A5 with command nine",
  0x1e6b:
    "send OUT with command nine\nA2 ← reply\nif W1 clear call error 42\nif A2.low in {1, 2} return\nelse call error 42",
  0x30c7:
    "count ← word(B3:A2 − 1)\nwrite low byte first, decrement B3 only on borrow\nif A2 + B3 carries set A1.low to zero\nelse set A1.low to 1 if both bytes are zero, 0 otherwise",
  0x3100:
    "select B4 across banks\ncommand ← 8\nrepeat poll until ready\n  if A1 ≥ 1 return\n  fetch byte at BD:A7 and retreat\n  if A1 ≥ 1 send command 10 and return\n  send command and set command to 9",
  0x3114:
    "after the fetch, full carry on A1 − 1 selects the last byte\nif set copy BE to A4, then call $3144\nelse call $3144 with the existing command",
  0x312c:
    "status ← A0.low\n0  change bank and call error 44\n1  repeat command four\n2  return to the transfer loop",
  0x3144:
    "OUT ← A5\nissue A4 and save status in A0\nno reply selects error 43\n0  error 44 (static offset)\n1 or 2  return immediately\nthe next fetch has its own readiness poll",
};

export const trainerPrinter = {
  0xc25:
    "status ← command four\n0  clear printer_state and printer_echo, report 0142\n1  poll again from $0C24\n2  send the pending character",
  0xc2b:
    "OUT ← B0 if B0 ≤ $5F else byte(B0 + $80)\ncommand ← byte(9 + B4)\nB0 ← reply\nreturn without decoding this status",
  0xc3b:
    "clear printer_state and printer_echo\nreport $62 (0142) on the CRT\nclear console_mode and return\nLIST resumes at $0C4F with B6 changed\nWRITE resumes at $09FB",
  0xcde:
    "DISPLAY at row fifteen\nif printer_echo ≥ 1 keep the mode\nelse clear console_mode\nW2 compares the full byte here",
  0xd13:
    "B8 ← byte(B8 + 1)\nB7 ← byte(B7 − 1)\nif B7.low ≠ 0 fetch the next character\nelse leave the loop through $0D1A\na starting count of $7C stops at $70",
  0x10eb:
    "DISPLAY on the last row\nW1 ← printer_echo.low ≥ 1\nif clear send $03 before dispatching\nelse dispatch with the screen intact",
  0x10f5:
    "TAPE or RECORD\nif interpreter_state ≠ 3 announce the command at $160D\nelse add 4 + 3 + 1 + 1 + 1 + $13\nreport octal 0035, leaving the field open",
  0x1fc6:
    "if B4 = 0 return for the CRT\nif printer_state = 0 initialize once\nif printer_state = 1 keep B4 and return\nif printer_state = 2 count ready replies",
  0x1fd0:
    "B1 ← reply to command one\nif command four returns 2 write state two\nelse write state one\ndispatch on the new state",
  0x1fe0:
    "if command four returns anything except 2 go to $1FF8\nB1 ← byte(B1 + 1)\nif B1 wrapped increment B4\nif this raises B4 to $A8 initialize again and clear B4\nelse repeat through $1FC6",
  0x1ff8:
    "nonready reply in state two\nif B0 ≠ CR clear B4\nreturn to $0C24 to poll for completion\nthe eventual command is 9 + B4",
};
export function checkDevice(p7, steps, i, ram, check) {
  const at = (n) => steps[i + n],
    pc = at(0)[0],
    dest = (n) => at(n)[1],
    acc = (n) => at(n)[3] & 255;
  const written = (n, addr, v) =>
    at(n).at(-5) === 1 && at(n).at(-4) === addr && at(n).at(-1) === v;
  const branch = (n, base, slot, next) =>
    at(n)[2] === 3 && at(n)[7] === base + 2 + slot && dest(n) === next;
  const status = (n) => at(n)[4] & 255,
    reply = (n) => Boolean(at(n)[4] & 256);
  function find(address, limit = 110, from = 1) {
    for (let n = from; n <= limit && i + n < steps.length; n++)
      if (at(n)[0] === address) return n;
    throw Error(
      "No $" +
        address.toString(16) +
        " after $" +
        pc.toString(16) +
        " at " +
        (i + 1),
    );
  }
  if (p7) {
    switch (pc) {
      case 0x11ac: {
        const s = status(0) & 15;
        check(
          !acc(0) &&
            written(1, 27, (ram[27] & 240) | s) &&
            dest(2) === (reply(0) ? 0x11b0 : 0x11f9),
        );
        if (reply(0)) check(dest(5) === (s === 2 ? 0x11b5 : 0x11fb));
        break;
      }
      case 0x1e58: {
        const s = status(0) & 15;
        check(
          acc(0) === 4 &&
            written(1, 26, status(0)) &&
            dest(2) === (reply(0) ? 0x1e5c : 0x1ef5),
        );
        if (!reply(0)) break;
        check(dest(5) === (s === 1 ? 0x1e57 : 0x1e61));
        if (s !== 1) check(dest(8) === (s === 2 ? 0x1e66 : 0x1ef5));
        if (s === 2)
          check(at(13)[0] === 0x1e6b && at(13)[9] === ram[29] && acc(13) === 9);
        break;
      }
      case 0x1e6b: {
        const s = status(0) & 15;
        check(
          acc(0) === 9 &&
            written(1, 26, status(0)) &&
            dest(2) === (reply(0) ? 0x1e6f : 0x1ef5),
        );
        if (reply(0)) {
          check(dest(5) === (s === 1 ? 0x1e79 : 0x1e74));
          if (s !== 1) check(dest(8) === (s === 2 ? 0x1e79 : 0x1ef5));
        }
        break;
      }
      case 0x30c7: {
        const remaining = (((ram[35] << 8) | ram[26]) - 1) & 65535;
        check(
          !acc(0) &&
            written(1, 26, remaining & 255) &&
            dest(2) === (ram[26] ? 0x30cf : 0x30cb),
        );
        if (!ram[26]) check(written(4, 35, remaining >> 8));
        check(
          written(find(0x30da, 16), 25, (ram[25] & 240) | Number(!remaining)),
        );
        break;
      }
      case 0x3100: {
        check(
          !acc(0) &&
            acc(2) === ram[36] &&
            dest(2) === 0x11aa &&
            !(at(3)[3] & 1024),
        );
        const select = find(0x11ac);
        if (!reply(select) || (status(select) & 15) !== 2) break;
        const init = find(0x3104);
        check(
          written(init + 1, 28, 8) &&
            written(init + 3, 46, 10) &&
            dest(init + 4) === 0x3123,
        );
        break;
      }
      case 0x3114: {
        const last = ram[25] >= 1;
        check(dest(0) === (last ? 0x311e : 0x3116));
        if (last) check(written(2, 28, ram[46]));
        check(dest(last ? 3 : 1) === 0x3144);
        break;
      }
      case 0x312c: {
        const s = ram[24] & 15;
        check(acc(0) === s && branch(0, pc, s, [0x3136, 0x3123, 0x3140][s]));
        if (!s) check(dest(2) === 0x13c5 && !(at(3)[3] & 1024));
        break;
      }
      case 0x3144: {
        const s = status(4) & 15;
        check(
          !acc(0) &&
            acc(4) === ram[28] &&
            at(4)[9] === ram[29] &&
            written(5, 24, status(4)),
        );
        check(dest(6) === (reply(4) ? 0x314c : 0x31f6));
        if (reply(4)) check(branch(8, 0x314d, s, s ? 0x3140 : 0x3136));
        break;
      }
    }
    return;
  }
  switch (pc) {
    case 0xc25: {
      const s = status(0);
      check(acc(0) === 4 && branch(1, 0xc26, s, [0xc3b, 0xc24, 0xc2b][s]));
      break;
    }
    case 0xc2b: {
      const c = ram[32],
        n = c > 95 ? 8 : 7;
      check(!acc(0) && dest(2) === (c > 95 ? 0xc30 : 0xc32));
      check(
        at(n + 1)[0] === 0xc38 &&
          at(n + 1)[9] === ((c + (c > 95 ? 128 : 0)) & 255) &&
          acc(n + 1) === ((9 + ram[36]) & 255),
      );
      check(written(n + 2, 32, status(n + 1)) && at(n + 3)[2] === 2);
      break;
    }
    case 0xc3b: {
      check(
        !acc(0) &&
          written(0, 0x86, 0) &&
          written(1, 0x62, 0) &&
          dest(3) === 0xd82 &&
          acc(3) === 0x62,
      );
      const end = find(0xc43, 4000);
      check(written(end, 0x60, 0) && at(end + 1)[2] === 2);
      break;
    }
    case 0xcde: {
      check(
        !acc(0) && ram[0x55] === 15 && dest(2) === (ram[0x62] ? 0xce5 : 0xce3),
      );
      if (!ram[0x62]) check(written(3, 0x60, 0));
      break;
    }
    case 0xd13: {
      const count = (ram[39] - 1) & 255;
      check(
        !acc(0) &&
          written(1, 40, (ram[40] + 1) & 255) &&
          written(3, 39, count) &&
          dest(5) === (count & 15 ? 0xd00 : 0xd1a),
      );
      break;
    }
    case 0x10eb: {
      const echo = ram[0x62] & 15;
      check(
        !acc(0) && ram[0x55] === 15 && dest(2) === (echo ? 0x10cb : 0x10f0),
      );
      if (!echo) check(acc(4) === 3 && dest(4) === 0xc59);
      break;
    }
    case 0x10f5: {
      const open = ram[0x31] === 3;
      check(!acc(0) && dest(2) === (open ? 0x1014 : 0x10fb));
      if (open) check(acc(9) === 0x1d && dest(9) === 0xd82);
      else check(branch(3, 0x10fb, 0, 0x160d));
      break;
    }
    case 0x1fc6: {
      check(!acc(0) && dest(1) === (ram[36] ? 0x1fc9 : 0x1ffd));
      if (ram[36]) {
        const state = ram[0x86];
        check(branch(3, 0x1fcb, state, [0x1fd0, 0x1ffd, 0x1fdf][state]));
      }
      break;
    }
    case 0x1fd0: {
      const ready = status(4) === 2;
      check(
        acc(1) === 1 &&
          written(2, 33, status(1)) &&
          acc(4) === 4 &&
          dest(6) === (ready ? 0x1fd9 : 0x1fda),
      );
      const n = ready ? 9 : 8;
      check(written(n, 0x86, ready ? 2 : 1) && dest(n + 1) === 0x1fc9);
      break;
    }
    case 0x1fe0: {
      const ready = status(0) === 2;
      check(acc(0) === 4 && dest(2) === (ready ? 0x1fe5 : 0x1ff8));
      if (!ready) break;
      const carry = ram[33] === 255;
      check(
        written(4, 33, (ram[33] + 1) & 255) &&
          dest(5) === (carry ? 0x1feb : 0x1fe9),
      );
      if (!carry) {
        check(dest(6) === 0x1fc6);
        break;
      }
      const high = (ram[36] + 1) & 255;
      check(
        written(7, 36, high) && dest(10) === (high === 0xa8 ? 0x1ff2 : 0x1fc6),
      );
      if (high === 0xa8)
        check(
          acc(12) === 1 &&
            written(13, 33, status(12)) &&
            written(14, 36, 0) &&
            dest(15) === 0x1ffd,
        );
      break;
    }
    case 0x1ff8: {
      const cr = ram[32] === 13;
      check(!acc(0) && dest(2) === (cr ? 0x1ffd : 0x1ff5));
      if (!cr) check(written(3, 36, 0) && dest(4) === 0x1ffd);
      break;
    }
  }
}
