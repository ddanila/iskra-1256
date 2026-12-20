// Inputs are the pre-instruction state from the independent reader replay.
// The directed 00AF / 07AA experiment in cosim never enters these counts.
export const trainerAlgorithms = {
  0x235c:
    "for pointer in [14, 9] reset to $00A8\ninterpreter_state ← 1, key_state ← 0\nfor pointer in [15, 2] reset to $00A8\ndispatch to $0F8E",
  0x3f00:
    "source ← A1:A2\ndestination ← B0 if B4 = 6, B0 − 3 if B4 = 12\nrepeat\n  decrement source, borrowing from its page at $00\n  B0 ← RAM[source], PAGE ← 0\n  RAM[destination] ← B0\n  increment destination and subtract two from B4\nuntil B4 = 0\nthree ← source",
  0xf:
    "S ← snapshot of pairs $08…$0F, followed by zero\nfor i = 0…7\n  write S[i].high to the low digit at A2\n  advance A0, testing W1 for $0F → $10\n  copy S[i+1] to A1 and its low digit to the high digit at A2\n  if last return, else advance A1 and A2\nmultiply uses A1 = $08, divide uses A2 = $08",
  0x6ef:
    "A0 ← 0, A1 ← 8\nrepeat\n  A2 ← RAM[A1]\n  RAM[A1] ← RAM[A0]\n  RAM[A0] ← A2\n  advance A0 and A1\nuntil the increment of A1 carries out of its low digit\nreturn without exchanging B2 and B3 again",
  0xaf: "x ← A2 & $7F, ACC = 0\nq ← x div 8, r ← x mod 8\nA2 ← 16q + r\nif q = 0 return\ncorrection ← −2q − 6[q ≥ 8] − 6[q ≥ 12]\nrepeat\n  A2 ← byte(A2 + correction)\n  correction ← −6\nuntil the low digit carries\nreturn tens and units, including tens 10…12 for x ≥ 100",
  0x7aa:
    "t ← A1.high, u ← A1.low\nACC ← −6t from six subtractions\nA1 ← byte(16t + u + ACC) = 10t + u\nreturn with ACC zero",
  0x482:
    "pair ← RAM[PAGE:A0]\nif $9D + pair ≥ 256 go to $04EA\nA1 ← pair\ncall $07AA to recover the binary scale\nstore the magnitude in BE at $048F",
  0x670:
    "A1 ← exponent & $C0 at $0669…$066B\nzero already left at $066C\nif 2 × A1 carries go to $067C\nelse A1 = $40, dispatch through $0674 to $09D7",
  0x9d7:
    "A0 ← 7\nclear pairs 7…0 on the current page\nB2 ← $40 (zero)\nif A3.low = 4 report 0127 through П9\nelse dispatch via $09AF to $07D6",
  0x73e:
    "B3 ← A0, B2 ← byte(B2 − 1)\nshift pairs 7…0 one digit toward pair 7\nkeep each old low digit in the new high half\nbring in the high digit from the preceding pair\nclear the low half of pair 0",
  0x1f6e:
    "BANK, call $20A2 in П9 with $A4\npointer_4 ← pointer_10\nA3 ← RAM[$43] (marker count)\nreturn to $2F8C in П9",
  0x1f92:
    "seen ← selector_count.low\nlimit ← A5.low from the control byte\nif seen < limit advance pointer four by three\nelse slot $1F99 selects $2EF5 for a position report",
  0x100:
    "S108 after an idle loop, RAM and P2 page retained\nempty stack, bank 0, ACC 0\ndispatch via $0102 to $0F00\nclear the CRT and read one key into B0\nresume at $0F0E with ACC 0, skipping cold initialization",
  0xc1f:
    "select device in OUT with command 0\nif it replies (W1 set) continue at $0C22\nelse clear printer_state and printer_echo\nreport $62 (0142) on the CRT\nclear console_mode and return",
  0x2082:
    "left ← pointer selected by ACC.high\nright ← pointer selected by ACC.low\nif pages differ return byte(right.page − left.page)\n  W1 compares the low nibbles, W2 the full pages\nif left.offset < right.offset return 0 with both carries\nelse return 1 with neither carry",
  0x2c74:
    "n ← selector_count\nif low(n) = 15 report grammar position via П10\nelse write byte(n + 1) to selector_count\nresume the workspace loop at $2C16",
  0x2ca5:
    "step ← current_byte\n0  start the record\n1  exchange digit groups through П10\n2  multiply the two extents\n3  store the size through pointer five\n4  scan an extent and count it\nCOMMON X(2,2) uses 0, 4, 1, 4, 2, 3",
  0x2e57:
    "end of pass zero, ACC = $98\npointer_8 ← pointer_9\nwhile pointer_3 ≠ $0E01 process a pending pair and advance pointer_8 by 7\npointer_9 ← pointer_8\nIn common-row this reload loses the temporary end $0119.",
  0x2e59:
    "if low byte = $01 test the page too ($0F01 still has 128 pairs)\nif pointer_3 = $0E01 save pointer_8 into pointer_9 and finish\nelse pop the descriptor address into pointer_5\nwrite pointer_8 at descriptor + 2\npointer_8 ← pointer_8 + 7 and repeat",
  0x2f14:
    "compare pointer_9 with pointer_8 at $2082\nif W1 then pointer_9 ← pointer_8\npointer_8 ← pointer_14\nif B7 = 4 and bit 5 of control_flags is clear append a pair\nelse continue at $2F11",
  0x33c9:
    "test size_high.low then the full size_low\nif either is nonzero store the next typed value\nelse increment size_high:size_low and enter $33D3\nbyte($45 − 4) = $41, report 0101",
  0x2854:
    "n ← size_high:size_low\ndelta ← 7n via $3E00\npointer_8 ← (pointer_8 + delta) mod 65536",
  0x2a76:
    "actual ← low(RAM[$51])\nformal ← B7.low\nif low(actual − formal) ≠ 0 report 0060 and reset pointer four\nelse test the Boolean flags at $2A86",
  0x2a86:
    "flags ← byte(RAM[$3C] + control_flags)\nif flags & $20 = 0 return\nelse add one to the diagnostic bias\nreport 0061 through $2A7F",
  0x2f85:
    "if B8 ≠ 0 append normally at $2F66\ncall $1F6E across banks\nrepeat\n  RAM[pointer_4] ← $A2\n  advance pointer_4\n  A3 ← byte(A3 − 1)\nuntil A3 = 0\ncommit the pair at $2F97",
  0x3b21:
    "pointer_13 holds required size\npointer_12 holds supplied size + 1 modulo 65536\ncompare the two pairs at $2082 with ACC = $DC\nif pages equal use required.offset < pointer_12.offset\nelse use low(pointer_12.page) ≥ low(required.page)\nif W1 restore the size at $3B25\nelse enter $3B39 and report 0100",
  0x3faa:
    "if BA.low = 0 return with W1 clear\nA6 ← control_flags\ndifference ← byte(selector_count − A6.low)\nW1 ← low(difference) ≠ 0 from SUBK 1\nreturn with that flag",
};

// These blocks have the same instruction sequence in the two ROMs.
// Only the page-local branch offsets move. Keep one prediction for both.
const counterpart = { 0x1308: 0xf, 0x1b06: 0x6ef, 0x1321: 0xaf, 0x1709: 0x7aa, 0x1100: 0x73e };
export const p7DigitAlgorithms = Object.fromEntries(
  Object.entries(counterpart).map(([pc, peer]) => [
    pc,
    trainerAlgorithms[peer],
  ]),
);

export function checkArgumentOrDigits(image, steps, i, ram, check) {
  const address = steps[i][0];
  const pc = image === "p7" ? counterpart[address] : address;
  const offset = address - pc;
  const at = (n) => steps[i + n];
  const dest = (n) => at(n)[1] - offset;
  const acc = at(0)[3] & 255,
    page = (at(0)[3] >> 11) << 8;
  const pair = (k) => 256 * ram[k] + ram[k + 1];
  // Bound each search by the longest path through this particular routine.
  function find(target, start, limit) {
    for (let n = start; n <= limit && i + n < steps.length; ++n)
      if (at(n)[0] === target + offset) return n;
    throw Error("Missing $" + target.toString(16) + " after step " + (i + 1));
  }
  function stored(n, addr, value) {
    const row = at(n);
    return row.at(-5) === 1 && row.at(-4) === addr && row.at(-1) === value;
  }
  switch (pc) {
    case 0x235c: {
      check(!acc && !page);
      for (const [n, cell] of [[5, 130], [16, 120], [31, 132], [42, 106]])
        check(stored(n, cell, 0) && stored(n + 4, cell + 1, 168));
      check(stored(23, 49, 1) && stored(24, 97, 0) && dest(49) === 0x0f8e);
      break;
    }
    case 0x3f00: {
      const digits = ram[36], count = digits / 2;
      let source = pair(25), destination = (ram[32] - (digits === 6 ? 0 : 3)) & 255;
      check(!acc && !page && (digits === 6 || digits === 12) &&
        dest(2) === (digits === 6 ? 0x3f06 : 0x3f05));
      let n = digits === 6 ? 5 : 6;
      for (let j = 0; j < count; ++j) {
        const borrow = !(source & 255);
        source = (source - 1) & 65535;
        check(stored(n + 1, 26, source & 255) && dest(n + 2) === (borrow ? 0x3f0c : 0x3f0e));
        if (borrow) {
          check(stored(n + 4, 25, source >> 8));
          n += 2;
        }
        check(at(n + 5).at(-4) === source &&
          stored(n + 6, 32, ram[source]) && stored(n + 9, destination, ram[source]) &&
          stored(n + 13, 36, digits - 2 * (j + 1)) &&
          dest(n + 16) === (j + 1 === count ? 0x3f1d : 0x3f08));
        n += 17;
        destination = (destination + 1) & 255;
      }
      check(stored(n + 1, 108, source >> 8) &&
        stored(n + 3, 109, source & 255) && at(n + 4)[2] === 2);
      break;
    }
    case 0xf: {
      // One iteration per visit, including the shared entry on the
      // second instruction group. One output aliases the source.
      const src = ram[24], whole = ram[25], split = ram[26];
      check(!acc && !page && src >= 8 && src <= 15 &&
        ((whole === src && split === src + 8) ||
         (split === src && whole === src + 8)));
      const first = ram[src] >> 4, last = src === 15;
      const next = last ? 0 : ram[src + 1];
      check(stored(1, split, (ram[split] & 240) | first) &&
        stored(3, 24, src + 1) &&
        dest(4) === (last ? 0x15 : 0x07));
      check(stored(last ? 5 : 6, whole, next) &&
        stored(last ? 6 : 10, split, ((next & 15) << 4) | first));
      if (last) check(at(7)[2] === 2);
      else check(stored(8, 25, whole + 1) && stored(12, 26, split + 1) &&
        dest(12) === 0xf);
      break;
    }
    case 0x6ef: {
      check(!acc && !page && stored(1, 25, 8) && stored(2, 24, 0));
      for (let k = 0; k < 8; ++k) {
        const n = 3 + 11 * k;
        check(stored(n + 1, 26, ram[8 + k]) &&
          stored(n + 3, 8 + k, ram[k]) && stored(n + 5, k, ram[8 + k]) &&
          stored(n + 7, 24, k + 1) && stored(n + 9, 25, k + 9) &&
          dest(n + 10) === (k === 7 ? 0x6ff : 0x6f3));
      }
      check(at(91)[2] === 2);
      break;
    }
    case 0xaf: {
      // (input & $F8) + input is stored as a byte. Bit seven cancels.
      const x = ram[26] & 127,
        q = x >> 3;
      let digits = (q << 4) + (x & 7);
      check(!acc && stored(3, 26, digits));
      check(dest(5) === (q ? 0xb7 : 0xcd));
      if (!q) break;
      check(dest(8) === (q < 8 ? 0xc3 : 0xbb));
      if (q >= 8) check(dest(11) === (q < 12 ? 0xc1 : 0xbf));
      let delta = -2 * q - (q >= 8 ? 6 : 0) - (q >= 12 ? 6 : 0);
      let j = find(0xca, 9, 21);
      for (;;) {
        const carry = (digits & 15) + (delta & 15) >= 16;
        digits = (digits + delta) & 255;
        check(stored(j, 26, digits) && dest(j + 1) === (carry ? 0xcd : 0xc7));
        if (carry) break;
        delta = -6;
        j += 4;
      }
      check(digits === 16 * Math.floor(x / 10) + (x % 10));
      break;
    }
    case 0x7aa: {
      const tens = ram[25] >> 4;
      check(!acc && (at(5)[4] & 255) === ((-6 * tens) & 255));
      check(stored(7, 25, tens * 10 + (ram[25] & 15)) && !(at(8)[3] & 255));
      break;
    }
    case 0x482: {
      const digits = ram[page + ram[24]];
      check(!acc && dest(2) === (digits >= 0x63 ? 0x4ea : 0x487));
      if (digits < 0x63)
        check(
          stored(4, 25, digits) &&
            dest(5) === 0x7aa &&
            stored(17, 46, 10 * (digits >> 4) + (digits & 15)),
        );
      break;
    }
    case 0x670:
      check([64, 128, 192].includes(ram[25]) && acc === ((2 * ram[25]) & 255));
      check(dest(0) === (ram[25] === 64 ? 0x672 : 0x67c));
      break;
    case 0x9d7:
      for (let n = 0; n < 8; ++n) check(stored(5 + 7 * n, page + 7 - n, 0));
      check(stored(find(0x9dd, 61, 65), 34, 64));
      check(
        dest(find(0x9ab, 64, 70)) === ((ram[27] & 15) === 4 ? 0x9b0 : 0x9ad),
      );
      break;
    case 0x73e: {
      check(
        !acc && stored(1, 35, ram[24]) && stored(3, 34, (ram[34] - 1) & 255),
      );
      let n = 4;
      for (let k = 7; k >= 0; --k) {
        const address = page + k,
          high = (ram[address] & 15) << 4;
        n = find(0x74e, n, n + 10);
        check(stored(n, address, high | (ram[address] & 15)));
        n = find(k ? 0x74a : 0x753, n, n + 8);
        check(stored(n, address, high | (k ? ram[address - 1] >> 4 : 0)));
      }
      break;
    }
    case 0x1f6e: {
      const n = find(0x1f75, 4, 32);
      check(
        !acc &&
          dest(2) === 0x20a2 &&
          stored(n, 27, ram[0x43]) &&
          dest(n + 1) === 0x2f8c,
      );
      check(
        stored(find(0x20a5, 3, n), 0x6e, ram[0x7a]) &&
          stored(find(0x20ab, 3, n), 0x6f, ram[0x7b]),
      );
      break;
    }
    case 0x1f92:
      check(
        !acc &&
          dest(2) === ((ram[0x4e] & 15) < (ram[29] & 15) ? 0x1f9a : 0x1f97),
      );
      break;
    case 0x100: {
      const key = find(0xc06, 1, 100);
      const save = find(0x1605, key, key + 16);
      check(
        !acc && !at(0)[5] && !(at(0)[3] & 1024) && at(0)[7] === 0x102 &&
        dest(0) === 0xf00 && dest(1) === 0x1600 &&
        at(key)[7] === 1 && (at(key)[3] & 255) === 4 &&
        stored(save, 0x20, at(key)[8]) && dest(save + 1) === 0xf02 &&
        dest(save + 2) === 0xf0e && stored(save + 3, 0x60, 0)
      );
      break;
    }
    case 0xc1f: {
      const reply = at(0)[4] & 256;
      check(!acc && at(0)[7] === at(0)[9] && dest(1) === (reply ? 0xc22 : 0xc3b));
      if (!reply) {
        const clear = find(0xc43, 6, 4000);
        check(stored(2, 0x86, 0) && stored(3, 0x62, 0) &&
          dest(5) === 0xd82 && (at(5)[3] & 255) === 0x62 &&
          stored(clear, 0x60, 0) && at(clear + 1)[2] === 2);
      }
      break;
    }
    case 0x2082: {
      const l = 0x66 + 2 * (acc >> 4), r = 0x66 + 2 * (acc & 15);
      const left = ram[l], right = ram[r], equal = left === right;
      const branch = find(0x2084, 1, 30);
      const less = ram[l + 1] < ram[r + 1];
      const result = equal
        ? (less ? 0x300 : 1)
        : ((right - left) & 255) | ((right & 15) >= (left & 15) ? 256 : 0) |
          (right >= left ? 512 : 0);
      const end = branch + (equal ? (less ? 10 : 9) : 3);
      check(dest(branch) === (equal ? 0x2089 : 0x2086) &&
        at(end)[2] === 2 && (at(end)[4] & 1023) === result);
      break;
    }
    case 0x2c74: {
      const n = ram[0x4e], full = (n & 15) === 15;
      check(!acc && dest(2) === (full ? 0x2c7e : 0x2c79));
      if (full) check(dest(3) === 0x213f && dest(find(0x2c80, 4, 10000)) === 0x2c16);
      else check(stored(4, 0x4e, n + 1) && dest(5) === 0x2c16);
      break;
    }
    case 0x2ca5: {
      const step = ram[0x47];
      check(!acc && at(1)[7] === 0x2ca9 + step &&
        dest(1) === [0x2cae, 0x2cb6, 0x2cba, 0x2cbe, 0x2cc6][step]);
      break;
    }
    case 0x2e57: {
      const write = find(0x20a5, 1, 24);
      check(acc === 0x98 && stored(write, 0x76, ram[0x78]) &&
        stored(find(0x20ab, write, write + 8), 0x77, ram[0x79]));
      const loop = find(0x2e59, write, write + 10);
      check(dest(loop + 2) === (ram[0x6d] === 1 ? 0x2e5f : 0x2e70));
      break;
    }
    case 0x2e59: {
      const cursor = pair(0x6c), end = pair(0x76);
      check(!acc && dest(2) === ((cursor & 255) === 1 ? 0x2e5f : 0x2e70));
      if ((cursor & 255) === 1)
        check(dest(5) === (cursor === 0xe01 ? 0x2e65 : 0x2e70));
      if (cursor === 0xe01) {
        const save = find(0x20a5, 6, 32);
        check(stored(save, 0x78, end >> 8) &&
          stored(find(0x20ab, save, save + 8), 0x79, end & 255));
      } else {
        const field = (pair(cursor - 2) + 2) & 65535;
        const patch = find(0x29e8, 3, 140);
        const first = find(0x223f, patch, patch + 80);
        const second = find(0x223f, first + 1, first + 80);
        const advance = find(0x203b, second, second + 60);
        check(stored(first, field, end >> 8) &&
          stored(second, (field + 1) & 65535, end & 255) &&
          stored(advance, 0x77, (end + 7) & 255));
      }
      break;
    }
    case 0x2f14: {
      const save = ram[0x76] === ram[0x78]
        ? ram[0x77] > ram[0x79]
        : (ram[0x76] & 15) >= (ram[0x78] & 15);
      const choose = find(0x2f18, 2, 40);
      check(!acc && dest(choose) === (save ? 0x2f1a : 0x2f1e));
      if (save) {
        const write = find(0x20a5, choose, choose + 24);
        check(stored(write, 0x78, ram[0x76]) &&
          stored(find(0x20ab, write, write + 8), 0x79, ram[0x77]));
      }
      const restart = find(0x2f20, choose, choose + 32);
      check(stored(find(0x20a5, restart, restart + 24), 0x76, ram[0x82]) &&
        stored(find(0x20ab, restart, restart + 24), 0x77, ram[0x83]));
      const result = find(0x2f25, restart, restart + 32);
      check(dest(result) === (ram[39] === 4 ? 0x2f27 : 0x2f11));
      if (ram[39] === 4)
        check(dest(result + 5) === (ram[0x44] & 32 ? 0x2f11 : 0x2f2b));
      break;
    }
    case 0x33c9: {
      const test = find(0x33cd, 2, 18);
      const empty = !(pair(0x7e) & 0x0fff);
      check(!acc && dest(test) === (empty ? 0x33cf : 0x33d7));
      if (empty) {
        const offset = find(0x33d4, test, test + 16);
        check((at(offset)[3] & 255) === 0xfc && dest(offset) === 0x34c6 &&
          (at(offset + 1)[4] & 255) === 0x41);
      }
      break;
    }
    case 0x2854: {
      const value = (pair(0x76) + 7 * pair(0x7e)) & 65535;
      const n = find(0x285f, 1, 100);
      check(
        !acc &&
          dest(0) === 0x3e00 &&
          stored(n, 0x76, value >> 8) &&
          stored(n + 2, 0x77, value & 255),
      );
      break;
    }
    case 0x2a76:
      check(!acc && dest(3) === ((ram[0x51] - ram[39]) & 15 ? 0x2a7f : 0x2a7c));
      break;
    case 0x2a86:
      check(
        !acc && dest(3) === ((ram[0x3c] + ram[0x44]) & 32 ? 0x2a8e : 0x2a91),
      );
      break;
    case 0x2f85: {
      check(!acc && dest(2) === (ram[40] ? 0x2f66 : 0x2f89));
      if (ram[40]) break;
      const count = ram[0x43] || 256,
        start = pair(0x7a);
      let n = 3;
      for (let k = 0; k < count; ++k) {
        n = find(0x223f, n, n + 64);
        check(stored(n, (start + k) & 65535, 0xa2));
        n = find(0x2f95, n, n + 32);
        check(dest(n) === (k + 1 === count ? 0x2f97 : 0x2f8c));
      }
      break;
    }
    case 0x3b21: {
      const needed = pair(0x80),
        bound = pair(0x7e),
        same = needed >> 8 === bound >> 8,
        fits = same ? needed < bound : ((bound >> 8) & 15) >= ((needed >> 8) & 15),
        branch = find(0x3b23, 1, 40);
      check(
        acc === 0xdc &&
          dest(0) === 0x2082 &&
          !!(at(branch)[3] & 256) === fits &&
          dest(branch) === (fits ? 0x3b25 : 0x3b39),
      );
      break;
    }
    case 0x3faa: {
      const counted = ram[42] & 15;
      check(!acc && dest(2) === (counted ? 0x3fae : 0x3fb0));
      if (counted) check(stored(5, 30, ram[0x44]));
      const mismatch = counted && (ram[0x4e] - ram[0x44]) & 15;
      check(!!(at(counted ? 10 : 3)[3] & 256) === !!mismatch);
      break;
    }
  }
}
