// Check the in-range directory separately from reads past its end.
// No static check is counted as a retired instruction or a table read.
export function checkLinkTables(rom) {
  const expect = (pc, bytes) => {
    if (bytes.some((b, k) => rom[pc + k] !== b))
      throw Error("Unexpected token reader at $" + pc.toString(16));
  };
  expect(0xa00, [0x49, 0x2d, 6, 0x30, 11, 0, 0x88, 0x26, 0x3b]);
  expect(0xb00, [0x88, 0x26, 0x3b]);
  expect(0xb6f, [0x23, 0xb5, 0x26, 0x3b]);
  expect(
    0xbb2,
    [0x23, 0xee, 0x46, 0x2e, 0xb8, 0x6c, 0xc9, 0x86, 0x68, 0x26, 0x3b],
  );
  expect(0xbfc, [0x31, 1, 0x30, 0x3b]);
  for (let token = 0xbe; token <= 0xfc; token++) {
    const lower = token <= 0xee;
    const size = rom[0xb00 | ((token + 0xb5) & 255)];
    const first = (lower ? 0xa00 : 0xb00) | rom[0xb00 | (token - 1)];
    if (
      !size ||
      first < (lower ? 0xa09 : 0xb03) ||
      first + size > (lower ? 0xb00 : 0xb6f)
    )
      throw Error("Token text outside the directory at $" + token.toString(16));
  }
  expect(0xb94, [2]);
  expect(0xbde, [0x9c]);
  expect(0xa9c, [0x50, 0x52]);
}

export const linkAlgorithms = {
  0xa00:
    "page ← $0A if B9 = 0 else $0B\nreturn ROM[page × 256 + B8]\nthe caller advances B8 without carrying into the page",
  0xb6f:
    "offset ← byte(ACC + $B5)\nreturn ROM[$0B00 + offset]\n$BE…$FC select lengths\n$FD…$FF read the instructions at $0BB2…$0BB4",
  0xbb2:
    "token ← B6\nB9 ← 0 if $EE − token has full carry else 1\nreturn ROM[$0B00 + byte(token − 1)]\n$DF selects $9C, the P in PROGRAM\n$FD…$FF select $31, $01 and $30 from code",
  0x296e:
    "select page zero\nB0 ← 8\nrepeat\n  RAM[A7] ← RAM[A6]\n  A6, A7, B0 ← each incremented modulo 256\nuntil B0 changes from $0F to $10 and sets W1\nreturn with W2 clear",
  0x2c02:
    "push stacked_code and clear it\nappend $8B through pointer_9\npointer_13 ← pointer_9\nappend the address in pointer_13, high byte first\nthis word initially names itself\ncontinue at append_expression_marker\nstop on a stack or translation collision",
  0x2c14:
    "append pointer_13 through pointer_9, high byte first\nafter each byte check for 0014 RECALL\non success dispatch to advance_workspace_cursor",
  0x2c30:
    "pointer_4 ← pop_word()\nwrite pointer_10.low at pointer_4\nincrement pointer_4 with carry\nwrite pointer_10.high there\ncontinue at $2C16",
  0x2cef:
    "A6 ← control_flags\nexpression_bit_five ← A6 AND $20\npending_real ← A6 AND $10\nselector_count ← A6 AND $0F\nreturn with ACC zero",
  0x30a0:
    "if name_match = 0 save a reference through $29EB\ntagged_code ← byte((unresolved_tag XOR $80) + execution_mode)\nappend tagged_code and control_flags through pointer_9\nreturn with ACC zero\n$300E may append the block link next",
  0x33da:
    "if pending_real ≠ 0 return\npending_real ← control_flags AND $10\nif pending_real ≠ 0 return\nif (B2 AND $3F) ≥ precision_digits\n  report 0104 at $33F4\nelse return without conversion",
  0x3c96:
    "pointer_7 ← pop_word()  (actual)\npointer_5 ← pop_word()  (formal)\npointer_5 ← word(pointer_5 + 2)\nwrite pointer_7 high then low at pointer_5\nrestore the address of the high byte\ncontinue at route_operand_precedence",
  0x3ebe:
    "B1 ← B2\ncopy precision_digits / 2 pairs starting at $07 in descending order\nadvance pointer_3 after each pair, carrying into its high byte\nappend B1 even for a leading $FF\nreport 0013 if pointer_3 now reaches the stack",
  0x3ec4:
    "B1 ← B3\ncopy precision_digits / 2 pairs starting at $0F in descending order\nappend B1 through pointer_3\nreturn past the header or report 0013 on collision",
  0x3fc5:
    "pointer_3 ← pointer_14\nwhile pointer_3 < pointer_9\n  append an unset field at pointer_3\n  if precision_digits = 6 advance three additional bytes\nreturn with ACC zero",
  0x3fc9:
    "compare pointer_3 with pointer_9 at $2082\nif W1 clear return\nelse set A4 and the leading pair to $FF\nappend the typed value\nadvance three extra bytes in RUN, none in D-RUN\ncompare again",
};

export function checkLink(steps, i, ram, check) {
  const at = (n) => steps[i + n],
    pc = at(0)[0],
    dest = (n) => at(n)[1],
    acc = (n) => at(n)[3] & 255;
  const pair = (addr) => (ram[addr] << 8) | ram[(addr + 1) & 65535];
  const stored = (n, addr, v) =>
    at(n).at(-5) === 1 && at(n).at(-4) === addr && at(n).at(-1) === v;
  const table = (n, slot) =>
    at(n)[2] === 4 && at(n)[7] === slot && acc(n + 1) === at(n)[8];
  function find(site, start, span = 100) {
    for (let n = start; n <= start + span && i + n < steps.length; n++)
      if (at(n)[0] === site) return n;
    throw Error(
      "Missing $" +
        site.toString(16) +
        " after $" +
        pc.toString(16) +
        " at step " +
        (i + 1),
    );
  }
  function write(site, start, address, value) {
    const n = find(site, start);
    check(stored(n, address & 65535, value));
    return n + 1;
  }
  // $2082 compares the full offset on the same page. On different
  // pages the caller sees the low-digit carry of the page subtraction.
  const below = (a, b) =>
    a >> 8 === b >> 8 ? a < b : ((b >> 8) & 15) >= ((a >> 8) & 15);
  function translation(start, address, value) {
    const n = write(0x223f, start, address, value);
    const ok = below((address + 1) & 65535, pair(0x6a));
    const test = find(0x21f8, n);
    check(dest(test) === (ok ? 0x21fd : 0x21fa));
    return ok ? test + 1 : 0;
  }
  if (pc !== 0xb6f) check(acc(0) === 0);
  switch (pc) {
    case 0xa00: {
      const upper = ram[41] !== 0;
      check(dest(1) === (upper ? 0xa03 : 0xa06));
      if (upper) check(at(2)[7] === 0xa05 && dest(2) === 0xb00);
      check(table(upper ? 4 : 3, (upper ? 0xb00 : 0xa00) | ram[40]));
      break;
    }
    case 0xb6f:
      check(table(1, 0xb00 | ((acc(0) + 0xb5) & 255)));
      break;
    case 0xbb2: {
      const token = ram[38],
        upper = Number(token > 0xee);
      check(
        dest(2) === (upper ? 0xbb7 : 0xbb8) && stored(3 + upper, 41, upper),
      );
      check(table(6 + upper, 0xb00 | ((token - 1) & 255)));
      break;
    }
    case 0x296e: {
      const src = ram[30],
        dst = ram[31];
      check(stored(1, 32, 8) && !(at(3)[3] >> 11));
      const written = new Map();
      for (let k = 0; k < 8; k++) {
        const n = 3 + 9 * k,
          from = (src + k) & 255,
          to = (dst + k) & 255;
        const b = written.get(from) ?? ram[from];
        check(at(n).at(-4) === from && stored(n + 1, to, b));
        written.set(to, b);
        check(
          stored(n + 3, 30, (from + 1) & 255) &&
            stored(n + 5, 31, (to + 1) & 255) &&
            stored(n + 7, 32, 9 + k),
        );
        check(
          (at(n + 8)[3] & 768) === (k === 7 ? 256 : 0) &&
            dest(n + 8) === (k === 7 ? 0x297c : 0x2972),
        );
      }
      break;
    }
    case 0x2c02: {
      const marker = pair(0x78),
        scope = (marker + 1) & 65535;
      check(acc(1) === ram[0x45] && dest(1) === 0x20bc);
      if (pair(0x6c) >= ((pair(0x66) - 1) & 65535)) {
        check(dest(find(0x20c1, 2)) === 0x20c8);
        break;
      }
      const n = find(0x2c06, 2, 200);
      check(stored(n, 0x45, 0));
      const next = translation(n, marker, 0x8b);
      if (!next) break;
      const high = write(0x20a5, next, 0x80, scope >> 8);
      const low = write(0x20ab, high, 0x81, scope & 255);
      const second = translation(low, scope, scope >> 8);
      if (!second) break;
      const end = translation(second, scope + 1, scope & 255);
      if (end) check(dest(find(0x2c12, end)) === 0x2c62);
      break;
    }
    case 0x2c14: {
      const addr = pair(0x78);
      const second = translation(1, addr, ram[0x80]);
      if (!second) break;
      const end = translation(second, addr + 1, ram[0x81]);
      if (end) check(at(find(0x2c16, end))[7] === 0x2c18);
      break;
    }
    case 0x2c30: {
      const addr = pair(pair(0x66));
      const high = write(0x223f, 1, addr, ram[0x7b]);
      const end = write(0x223f, high, addr + 1, ram[0x7a]);
      check(dest(find(0x2c3c, end)) === 0x2c16);
      break;
    }
    case 0x2cef: {
      const flags = ram[68];
      check(
        stored(1, 30, flags) &&
          stored(4, 60, flags & 32) &&
          stored(7, 61, flags & 16) &&
          stored(9, 78, flags & 15) &&
          acc(10) === 0,
      );
      break;
    }
    case 0x30a0: {
      const matched = ram[43] !== 0,
        addr = pair(0x78),
        tag = ((ram[40] ^ 128) + ram[0x51]) & 255;
      check(dest(2) === (matched ? 0x30a7 : 0x30a4));
      if (!matched) check(dest(4) === 0x29eb);
      const n = find(0x30a7, 3, 300);
      check(stored(n + 3, 0x46, tag));
      const next = translation(n + 4, addr, tag);
      if (!next) break;
      const end = translation(next, addr + 1, ram[68]);
      if (end) check(acc(find(0x30b6, end)) === 0);
      break;
    }
    case 0x33da: {
      const right = ram[61],
        left = ram[68] & 16;
      check(dest(2) === (right ? 0x33f3 : 0x33df));
      if (right) break;
      check(stored(5, 61, left) && dest(8) === (left ? 0x33f3 : 0x33ea));
      if (left) break;
      const fault = (ram[34] & 63) >= ram[91];
      check(stored(10, 32, ram[91]) && dest(14) === (fault ? 0x33f4 : 0x33f3));
      break;
    }
    case 0x3c96: {
      const stack = pair(0x66),
        actual = pair(stack),
        addr = (pair((stack + 2) & 65535) + 2) & 65535;
      check(acc(1) === 0x74 && dest(1) === 0x2175);
      const second = find(0x3c9c, 2);
      check(acc(second) === 0x70 && dest(second) === 0x2175);
      const n = find(0x3ca4, second + 1, 120);
      check(acc(n) === 0x75 && dest(n) === 0x2817);
      const low = write(0x223f, n + 1, addr, actual >> 8);
      const end = write(0x223f, low, addr + 1, actual & 255);
      check(dest(find(0x3ca6, end)) === 0x3c02);
      break;
    }
    case 0x3ebe:
    case 0x3ec4: {
      const first = pc === 0x3ebe,
        addr = pair(0x6c),
        count = ram[91] / 2,
        header = ram[first ? 34 : 35];
      check((count === 3 || count === 6) && stored(1, 33, header));
      let n = 3;
      for (let k = 0; k < count; k++)
        n = write(0x3e55, n, addr + k, ram[(first ? 7 : 15) - k]);
      const end = write(0x223f, n, addr + count, header);
      const full = ((addr + count + 1) & 65535) >= pair(0x66);
      const branch = find(0x225a, end);
      check(dest(branch) === (full ? 0x225d : 0x225c));
      if (full) check(dest(branch + 1) === 0x20ed);
      else check(acc(find(0x3edd, branch)) === 0);
      break;
    }
    case 0x3fc5: {
      const high = write(0x20a5, 2, 0x6c, ram[0x82]);
      const end = write(0x20ab, high, 0x6d, ram[0x83]);
      check(at(end + 1)[0] === 0x3fc9);
      break;
    }
    case 0x3fc9: {
      const addr = pair(0x6c),
        room = below(addr, pair(0x78)),
        short = ram[91] === 6;
      const n = find(0x3fcd, 2);
      check(dest(n) === (room ? 0x3fd0 : 0x3fcf));
      if (!room) break;
      check(stored(n + 3, 28, 255) && stored(n + 5, 7, 255));
      const test = find(0x3fd6, n + 6, 200);
      check(dest(test) === (short ? 0x3fd8 : 0x3fc9));
      if (short)
        check(
          acc(test + 2) === 0x33 && dest(find(0x3fdc, test + 3)) === 0x3fc9,
        );
      break;
    }
  }
}
