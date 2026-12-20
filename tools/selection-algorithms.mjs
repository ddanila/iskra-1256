// The same two bytes hold pointer twelve, a dimension and a SWITCH index.
// Predict from the incoming word too. Returning from 0013 preserves it.
export const selectionAlgorithms = {
  0x2500:
    "tag ← RAM[$47]\nslot ← $38 + low(tag)\nif high(RAM[slot]) ≠ high(tag) set workspace_flag to one\nresume at $250F",
  0x2512:
    "tag ← RAM[$47]\nslot ← $38 + low(tag)\nRAM[slot] ← tag & $F0\n$82 and $02 set and clear the same byte at $3A",
  0x3f7c:
    "if bit five of control_flags is set\n  store the Boolean byte from $42 at pointer seven\nelse apply pending conversion\n  clear the expression flags and store a numeric field at seven",

  0x2312:
    "n ← B2 + 1\nif B2 ≥ 3 report 0013 and return with the old word\nclear $7E and read n digits from $07 high, $07 low, $06 high\n$7E:$7F ← their unsigned binary value",
  0x231e:
    "A0 ← RAM[$07]\nRAM[$7F] ← high(A0)\nignore the other digits and return",
  0x2325: "A1 ← RAM[$07]\nfall through to convert the packed byte",
  0x2328:
    "t ← high(A1)\nu ← low(A1)\nRAM[$7F] ← byte(A1 − 6 × t) = 10 × t + u\nreturn without changing the high byte",
  0x2332:
    "h ← high(RAM[$07])\nA1 ← join(low(RAM[$07]), high(RAM[$06]))\nconvert A1 into RAM[$7F]\nread high(100 × h) from $2308 + h\nadd the low byte from $22FF + h to RAM[$7F]\nif W2 increment RAM[$7E]",
  0x2352:
    "call the diagnostic with $0B (octal 0013)\nreturn at $2356 without replacing the size\nSWITCH still tests both the old page and, if zero, the old offset",
  0x3b3f:
    "count ← RAM[--pointer_3]\nif sign set or zero code report 0103\ncall decode_dimension even if more than three digits\nif $7E ≠ 0 report 0103\nA6 ← RAM[$7F]\nif count < A6 report 0103\nelse restore the list, even if A6 is zero",
  0x3b58:
    "report $43 (octal 0103) with the name\nadvance pointer zero by three\nresume the precedence scan at $3B0A",
  0x3b62:
    "pointer_2 ← word(pointer_0) + 5\npointer_0 ← pointer_0 + 2\nscan the list with A6 as the remaining count",
  0x3b6a:
    "repeat\n  BF ← RAM[pointer_2++]\n  if BF ≥ $20 skip this spelling or punctuation byte\n  else\n    A6 ← byte(A6 − 1)\n    if A6 = 0 follow this reference\n    else advance past its low byte\na starting zero takes 256 decrements",
  0x3b7a:
    "pointer_4 ← pointer_2++\npointer_6 ← join(BF, RAM[pointer_4])\nfollow the control bytes at pointer six\non return resume the precedence scan",
};

export function checkSelection(steps, i, ram, check, capacity) {
  const at = (n) => steps[i + n],
    to = (n) => at(n)[1],
    pc = at(0)[0],
    acc = at(0)[3] & 255;
  const byte = (p) => ((p & 65535) < capacity ? ram[p & 65535] : 0);
  const word = (p) => byte(p) * 256 + byte(p + 1);
  function seek(target, start = 1, max = 128) {
    for (let n = start; n <= start + max && i + n < steps.length; n++)
      if (at(n)[0] === target) return n;
    throw Error("Missing $" + target.toString(16) + " from step " + (i + 1));
  }
  function store(n, addr, value) {
    const t = at(n);
    return t.at(-5) === 1 && t.at(-4) === addr && t.at(-1) === value;
  }
  const b = ram[34],
    pair = ram[7],
    lead = pair >> 4;
  const tens = pair & 15,
    units = ram[6] >> 4;
  const number =
    b === 0
      ? lead
      : b === 1
        ? 10 * lead + tens
        : b === 2
          ? 100 * lead + 10 * tens + units
          : word(126);
  check(!acc);
  switch (pc) {
    case 0x2500:
    case 0x2512: {
      const tag = ram[71],
        slot = 56 + (tag & 15),
        value = tag & 240;
      check(store(1, 25, tag) && store(4, 24, slot));
      if (pc === 0x2512) check(store(7, slot, value) && to(8) === 0x250f);
      else {
        const match = (ram[slot] & 240) === value;
        check(to(8) === (match ? 0x250f : 0x250c));
        if (!match) check(store(10, 54, 1));
      }
      break;
    }
    case 0x3f7c: {
      const branch = seek(0x3f7e),
        single = (ram[0x44] & 32) !== 0;
      check(to(branch) === (single ? 0x3f80 : 0x3f88));
      if (single) {
        const address = word(116),
          out = at(seek(0x223f, branch));
        check(out.at(-4) === address && out.at(-1) === ram[66]);
      } else check((at(seek(0x3f8e, branch, 8192))[3] & 255) === 0x74);
      break;
    }
    case 0x2312: {
      check(to(2) === (b >= 3 ? 0x2352 : 0x2316));
      if (b >= 3) break;
      check(
        store(3, 126, 0) &&
          at(5)[7] === 0x231b + b &&
          to(5) === [0x231e, 0x2325, 0x2332][b],
      );
      const low = seek([0x2322, 0x232f, 0x2349][b]);
      check(store(low, 127, number & 255));
      break;
    }
    case 0x231e:
      check(store(1, 24, pair) && store(3, 127, lead) && at(4)[2] === 2);
      break;
    case 0x2325:
      check(store(1, 25, pair) && to(1) === 0x2328);
      break;
    case 0x2328:
      check(store(7, 127, ram[25] - 6 * (ram[25] >> 4)) && at(8)[2] === 2);
      break;
    case 0x2332: {
      const high = (100 * lead) >> 8,
        low = (100 * lead) & 255;
      check(
        b === 2 && lead >= 1 && lead <= 9 && store(7, 25, 16 * tens + units),
      );
      const first = seek(0x2341),
        second = first + 4;
      check(
        at(first)[7] === 0x2308 + lead &&
          at(first)[8] === high &&
          store(first + 1, 126, high),
      );
      check(at(second)[7] === 0x22ff + lead && at(second)[8] === low);
      const carry = low + 10 * tens + units >= 256;
      check(
        store(second + 2, 127, number & 255) &&
          to(second + 3) === (carry ? 0x234e : 0x234d),
      );
      if (carry) check(store(second + 5, 126, high + 1));
      check(at(second + (carry ? 6 : 4))[2] === 2);
      break;
    }
    case 0x2352: {
      check(b >= 3 && (at(1)[3] & 255) === 11 && to(1) === 0x214d);
      const ret = seek(0x2356, 2, 8192);
      for (let j = 2; j < ret; j++) {
        const t = at(j);
        for (let k = t[2] < 3 ? 7 : t[2] < 5 ? 9 : 10; k < t.length; k += 5)
          if (t[k] === 1) check(t[k + 1] !== 126 && t[k + 1] !== 127);
      }
      break;
    }
    case 0x3b3f: {
      const count = byte(word(108) - 1),
        sign = b >= 128,
        zero = b === 64 && !pair;
      const item = seek(0x3b41);
      check(store(item, 27, count));
      const s = seek(0x3b44, item);
      check(to(s) === (sign ? 0x3b58 : 0x3b46));
      if (sign) break;
      const z = seek(0x3b48, s);
      check(to(z) === (zero ? 0x3b58 : 0x3b4a));
      if (zero) break;
      const page = seek(0x3b4c, z, 8192);
      check(
        at(page).at(-1) === number >> 8 &&
          to(page + 2) === (number >= 256 ? 0x3b58 : 0x3b51),
      );
      if (number < 256)
        check(
          store(page + 4, 30, number) &&
            to(page + 7) === (number <= count ? 0x3b62 : 0x3b58),
        );
      break;
    }
    case 0x3b58: {
      const end = seek(0x3b5c, 2, 8192);
      check((at(1)[3] & 255) === 0x43 && (at(end + 1)[3] & 255) === 3);
      const move = seek(0x203b, end);
      check(
        store(move, 0x67, (ram[103] + 3) & 255) &&
          to(seek(0x3b60, move)) === 0x3b0a,
      );
      break;
    }
    case 0x3b62: {
      const sp = word(102),
        head = word(sp);
      const hi = seek(0x217a),
        lo = seek(0x2183, hi),
        bump = seek(0x203b, lo);
      check(store(hi, 106, head >> 8) && store(lo, 107, head & 255));
      check(
        store(bump, 107, (head + 5) & 255) &&
          at(seek(0x3b6a, bump))[3] % 256 === 0,
      );
      break;
    }
    case 0x3b6a: {
      const addr = word(106),
        v = byte(addr),
        read = seek(0x2133),
        test = seek(0x3b6f, read);
      check(at(read).at(-4) === addr && at(read).at(-1) === v);
      check(to(test) === (v >= 32 ? 0x3b6a : 0x3b71));
      if (v < 32)
        check(
          store(test + 2, 30, (ram[30] - 1) & 255) &&
            to(test + 4) === (ram[30] === 1 ? 0x3b7a : 0x3b76),
        );
      break;
    }
    case 0x3b7a: {
      const cursor = word(106),
        first = seek(0x20a5),
        second = seek(0x20ab, first);
      check(store(first, 110, cursor >> 8) && store(second, 111, cursor & 255));
      check(
        store(seek(0x3203, second), 114, ram[47]) &&
          store(seek(0x3207, second), 115, byte(cursor)),
      );
      break;
    }
    default:
      throw Error("Unreviewed selection algorithm");
  }
}
