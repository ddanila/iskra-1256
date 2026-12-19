// These predictions start from RAM on entry. The replay engine independently
// checks instruction effects, the return stack, banking and all memory events.
export const transferAlgorithms = {
  0x2000:
    "low ← byte(pointer_2.low + ACC)\ndiscard the carry from that sum\npointer_2.low ← byte(low + 1)\nif low = $FF increment pointer_2.high modulo 256\nreturn with ACC zero",
  0x2a22:
    "if BC ≠ 0 and ($44 & $10) = 0 report octal 0071 via П10\nclear bit seven of the name tag\nbind the reference even after the diagnostic",
  0x2a92:
    "BF ← RAM[pointer_4]\nif BF < $80 or BF ≥ $90 step one byte and repeat\nB7 ← BF & 15\nif B7 = 14 skip the tag and both link bytes, repeat\nreturn with pointer_4 still on the tag",
  0x2b46:
    "BB ← ACC, BD ← 0\nrepeat backwards by three bytes from pointer_8\n  skip tag $80\n  n ← tag & 15\n  if n = 0 set BD ← tag & $20\n    if bit six clear return, else increment BC and continue\n  compare n with $43 and the spelling before the saved address with the spelling at pointer_10\n  if equal unpack tag, class and control, set BB ← $80 and return",
  0x2be6:
    "B8, B9, BA, $3E ← separate masks $80, $40, $20, $10 of BE\npointer_6 ← pointer_4\n$46 ← RAM[pointer_4], B7 ← $46 & 15\nincrement pointer_4, $44 ← RAM[pointer_4]",
  0x2f0d:
    "pass byte($3C + ACC) to the editor\nbias 0 gives 0074, 2 gives 0076, 3 gives 0077\ncontinue scanning declarations",
  0x2f78:
    "if BB = 0 append the ordinary record\nelse if low($51 − B7) ≠ 0 report 0076\nelse check B8 before overwriting the formal spelling",
  0x2faf:
    "if B7 = 9 specialize EXTERNAL at $2FBD\nelse check the class at $2A76 and compare the argument count at $2FB6",
  0x2fb6:
    "difference ← byte($4E − low($44))\nW1 ← low(difference) ≠ 0 from subtracting one\nif W1 report 0077, else commit the reference pair",
  0x2fbd:
    "RAM[pointer_6] ← byte(($46 & $F0) + $51)\n$44 ← byte($44 + $4E)\nRAM[pointer_4] ← $44\ntag and commit the pair",
  0x2fe0:
    "pointer_5 ← word(pointer_5 + 2)\nif $51 = 9 append without comparing signatures\nelse match_external_signature",
  0x2fec:
    "value ← B2\nif B8 = 0 and B7 = 7 set bit four in value\nappend value and the pair from $70",
  0x3169:
    "if B7 ≠ 7 report 0060\nif B8 = 0 report 0064\nelse resolve the label and repeat the name search",
  0x31a7:
    "if B8 = 0 report 0067\nelse if ($44 & $20) = 0 report 0071\nelse take the ordinary transfer",
  0x31bd:
    "if the saved bit four at $3E is nonzero report 0072\nelse take the ordinary transfer",
  0x3202:
    "pointer_6 ← BF × 256 + RAM[pointer_4]\npointer_4 ← pointer_6\nBF ← RAM[pointer_4], advance pointer_4\nif BF < $20 set B9 to one and follow the next link\nelse read the following control byte",
  0x366f:
    "ACC ← expression_mode\nkeep ACC across XOR $00 and two calls\nadvance_pointer_two adds ACC as well as one\nadvance_pointer_two again with zero ACC",
  0x3692:
    "append pointer_0 high then low at pointer_3\nadvance pointer_3 by two\nstore the new pointer_3 in the word at pointer_2\nadvance pointer_2 past that word",
  0x375c:
    "A6 ← $44 & 15\nwhile A6 ≠ 0\n  decrement A6\n  push low(pointer_3), high(pointer_3), $21 on the descending stack\n  wrap at zero, writes outside installed memory have no effect\npointer_2 ← pointer_6\ntest numeric mode and dispatch",
  0x38ed:
    "pointer_3 ← big-endian word at pointer_7\npointer_0 ← word at pointer_3 − 2\nleave pointer_7 and the new pointer_3 in place\nif the block entry was skipped, even a self-reference is used",
};

export function checkTransfer(steps, i, ram, check, capacity = 65536) {
  const at = (n) => steps[i + n];
  const pc = at(0)[0],
    acc = at(0)[3] & 255;
  const dest = (n) => at(n)[1];
  const before = (n) => at(n)[3] & 255;
  const word = (a) => (ram[a] << 8) | ram[(a + 1) & 65535];
  const pointer = (n) => word(0x66 + n * 2);
  const stored = (n, addr, byte) =>
    at(n).at(-5) === (addr < capacity ? 1 : 3) && at(n).at(-4) === addr && at(n).at(-1) === byte;
  function find(target, start, span) {
    for (let n = start; n <= start + span && i + n < steps.length; n++)
      if (at(n)[0] === target) return n;
    throw Error(
      "Missing $" + target.toString(16) + " after step " + (i + start),
    );
  }
  switch (pc) {
    case 0x2000: {
      const low = (ram[0x6b] + acc) & 255;
      check(
        stored(1, 0x6b, (low + 1) & 255) &&
          dest(2) === (low === 255 ? 0x2006 : 0x2005),
      );
      if (low === 255) check(stored(4, 0x6a, (ram[0x6a] + 1) & 255));
      break;
    }
    case 0x2a22: {
      const crossed = ram[44],
        throughSwitch = ram[0x44] & 16;
      check(!acc && dest(1) === (crossed ? 0x2a25 : 0x2a2d));
      if (crossed) {
        check(dest(6) === (throughSwitch ? 0x2a2d : 0x2a29));
        if (!throughSwitch) check(before(8) === 0x39 && dest(8) === 0x2148);
      }
      const bind = find(0x30bc, 2, 50000);
      check(stored(bind, 46, ram[46] & 127));
      check(stored(find(0x223f, bind, 50), pointer(8), ram[46] & 127));
      break;
    }
    case 0x2a92: {
      const start = pointer(4),
        value = ram[start];
      const first = find(0x2a97, 1, 50);
      check(!acc && dest(first) === (value < 128 ? 0x2aad : 0x2a99));
      if (value >= 128)
        check(dest(first + 3) === (value >= 144 ? 0x2aad : 0x2a9e));
      if (value >= 128 && value < 144) {
        check(
          stored(first + 6, 39, value & 15) &&
            dest(first + 9) === (value === 142 ? 0x2aa7 : 0x2ab1),
        );
        if (value !== 142) break;
      }
      const delta = value === 142 ? 3 : 1;
      const end = find(0x2a92, first, 65);
      check(
        stored(
          find(delta === 3 ? 0x203b : 0x2017, first, end - first),
          0x6f,
          (start + delta) & 255,
        ),
      );
      check(dest(end - 1) === pc);
      break;
    }
    case 0x2b46: {
      // The address in a table row points just after the spelling. Derive
      // the match from the bytes there before consulting any branch result.
      let cursor = pointer(8),
        crossed = ram[44],
        n = 2;
      const query = pointer(10),
        need = ram[0x43];
      check(stored(0, 43, acc) && stored(1, 45, 0));
      for (;;) {
        cursor = (cursor - 3) & 65535;
        const tag = ram[cursor],
          len = tag & 15,
          record = word((cursor + 1) & 65535);
        n = find(0x2807, n + 1, 110);
        check(stored(n, 0x6e, record >> 8));
        n = find(0x2811, n + 1, 66);
        check(stored(n, 0x6f, record & 255));
        n = find(0x2be0, n + 1, 105);
        check(
          dest(n) === (tag === 128 ? 0x2bcc : 0x2be2) &&
            before(n) === (tag ^ 128),
        );
        if (tag === 128) continue;
        if (!len) {
          n = find(0x2b50, n, 22);
          check(stored(n, 45, tag & 32));
          if (!(tag & 64)) {
            check(at(n + 4)[0] === 0x2b56);
            break;
          }
          crossed = (crossed + 1) & 255;
          check(stored(n + 5, 44, crossed));
          continue;
        }
        n = find(0x2b5f, n, 22);
        const equalLength = (need & 15) === len;
        check(dest(n) === (equalLength ? 0x2b61 : 0x2b48));
        if (!equalLength) continue;
        let equal = true;
        for (let k = 0; k < len; k++) {
          const left = ram[(record - len + k) & 65535],
            right = ram[(query + k) & 65535];
          n = find(0x2b74, n + 1, 160);
          equal = left === right;
          check(dest(n) === (equal ? 0x2b76 : 0x2b48));
          if (!equal) break;
        }
        if (!equal) continue;
        n = find(0x2b81, n, 60);
        check(stored(find(0x2a68, n, 82), 0x46, ram[record]));
        check(stored(find(0x2a6e, n, 126), 0x44, ram[(record + 1) & 65535]));
        check(stored(find(0x2b85, n, 150), 43, 128));
        break;
      }
      break;
    }
    case 0x2be6: {
      const tag = ram[46],
        field = pointer(4);
      check(!acc);
      [40, 41, 42, 0x3e].forEach((a, k) =>
        check(stored(2 + 3 * k, a, tag & (128 >> k))),
      );
      const j = find(0x2a68, 12, 70);
      check(stored(j, 0x46, ram[field]));
      check(stored(find(0x2a6e, j, 70), 0x44, ram[(field + 1) & 65535]));
      check(stored(find(0x2a74, j, 80), 39, ram[field] & 15));
      break;
    }
    case 0x2f0d:
      check(before(1) === ((0x3c + acc) & 255) && dest(1) === 0x2148);
      break;
    case 0x2f78:
      check(!acc && dest(1) === (ram[43] ? 0x2f7b : 0x2f66));
      if (ram[43])
        check(dest(5) === ((ram[0x51] - ram[39]) & 15 ? 0x2f81 : 0x2f85));
      break;
    case 0x2faf:
      check(!acc && dest(2) === (ram[39] === 9 ? 0x2fbd : 0x2fb4));
      break;
    case 0x2fb6: {
      const diff = ram[0x4e] - (ram[0x44] & 15);
      check(
        !acc &&
          before(7) === ((diff - 1) & 255) &&
          dest(7) === (diff & 15 ? 0x2fba : 0x2f97),
      );
      break;
    }
    case 0x2fbd: {
      const use = ((ram[0x46] & 240) + ram[0x51]) & 255;
      const count = (ram[0x44] + ram[0x4e]) & 255;
      const k = find(0x223f, 1, 48);
      check(!acc && stored(k, pointer(6), use));
      check(stored(find(0x2af5, k, 20), 0x44, count));
      check(stored(find(0x223f, k + 1, 48), pointer(4), count));
      break;
    }
    case 0x2fe0: {
      const n = find(0x203b, 1, 24);
      check(!acc && stored(n, 0x71, (pointer(5) + 2) & 255));
      check(dest(find(0x2fe8, n, 22)) === (ram[0x51] === 9 ? 0x2f66 : 0x2fea));
      break;
    }
    case 0x2fec: {
      const mark = !ram[40] && ram[39] === 7;
      check(!acc && dest(2) === (ram[40] ? 0x2f66 : 0x2ff0));
      const n = find(0x2f67, 3, 12);
      check(before(n) === (ram[34] | (mark ? 16 : 0)));
      break;
    }
    case 0x3169:
      check(!acc && dest(2) === (ram[39] === 7 ? 0x316e : 0x312e));
      if (ram[39] === 7) check(dest(4) === (ram[40] ? 0x3171 : 0x312d));
      break;
    case 0x31a7:
      check(!acc && dest(1) === (ram[40] ? 0x31aa : 0x312a));
      if (ram[40]) check(dest(6) === (ram[0x44] & 32 ? 0x31ae : 0x3129));
      break;
    case 0x31bd:
      check(!acc && dest(2) === (ram[0x3e] ? 0x3128 : 0x31c2));
      break;
    case 0x3202: {
      const link = (ram[47] << 8) | ram[pointer(4)];
      const tag = ram[link];
      check(!acc && stored(1, 0x72, link >> 8));
      check(stored(find(0x3207, 2, 30), 0x73, link & 255));
      const n = find(0x3212, 1, 160);
      check(dest(n) === (tag < 32 ? 0x323b : 0x3214));
      if (tag < 32) check(stored(n + 2, 41, 1) && dest(n + 3) === pc);
      break;
    }
    case 0x366f:
      check(
        !acc &&
          before(2) === ram[0x38] &&
          dest(2) === 0x364f &&
          at(5)[0] === 0x2000 &&
          before(5) === ram[0x38],
      );
      break;
    case 0x3692: {
      const saved = pointer(0),
        target = pointer(2),
        base = pointer(3);
      const end = (base + 2) & 65535;
      check(!acc && before(1) === 0x66 && dest(1) === 0x2244);
      let n = 1;
      for (const [addr, value] of [
        [base, saved >> 8],
        [(base + 1) & 65535, saved & 255],
        [target, end >> 8],
        [(target + 1) & 65535, end & 255],
      ]) {
        n = find(0x223f, n + 1, 120);
        check(stored(n, addr, value));
      }
      check(dest(find(0x369a, n, 40)) === 0x364f);
      break;
    }
    case 0x375c: {
      const count = ram[0x44] & 15,
        target = pointer(6);
      let top = pointer(0),
        j = 4;
      check(!acc && stored(2, 30, count));
      for (let k = count; k; k--) {
        check(dest(j) === 0x3763 && stored(j + 2, 30, k - 1));
        for (const v of [ram[0x6d], ram[0x6c], 0x21]) {
          j = find(0x223f, j + 1, 70);
          top = (top - 1) & 65535;
          check(stored(j, top, v));
        }
        j = find(0x3761, j, 25);
      }
      check(dest(j) === 0x376f);
      check(stored(find(0x20a5, j, 32), 0x6a, target >> 8));
      check(stored(find(0x20ab, j, 36), 0x6b, target & 255));
      break;
    }
    case 0x38ed: {
      const end = word(pointer(7)),
        saved = word((end - 2) & 65535);
      check(!acc && before(1) === 0x37 && dest(1) === 0x2964);
      let n = 1;
      for (const [site, addr, value] of [
        [0x2807, 0x6c, end >> 8],
        [0x2811, 0x6d, end & 255],
        [0x221c, 0x67, saved & 255],
        [0x2225, 0x66, saved >> 8],
        [0x203b, 0x6d, end & 255],
      ]) {
        n = find(site, n + 1, 80);
        check(stored(n, addr, value));
      }
      break;
    }
  }
}
