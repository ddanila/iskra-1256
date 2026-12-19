// Predict cassette effects from caller inputs, RAM and the controller lines.
// Count the delay in retired instructions, independently of any tape speed.
import { decode } from "./reader.mjs";

const replies = [0x6a, 0x5b, 0x6f, 0x6c];

// Check the dependency on IN even for status/input pairs absent from
// the recordings. No IO status survives XCHG in ACC. ADD replaces the
// IO flags, AND replaces them again before BNW1. No branch intervenes.
export function checkReadyTest(rom) {
  const path = [
    [2, "add", { value: 15 }],
    [1, "io"],
    [1, "exchange"],
    [1, "store", { addr: 25, mask: 255, indirect: false }],
    [1, "add", { addr: 25, mask: 255, indirect: false }],
    [2, "and", { value: 1 }],
    [2, "!W1", { addr: 0x1f5d }],
    [2, "call", { addr: 0x0115 }],
    [1, "return"],
  ];
  let pc = 0x1f51;
  for (const [width, op, fields = {}] of path) {
    const d = decode(pc, rom, width);
    if (d.op !== op || Object.entries(fields).some(([k, v]) => d[k] !== v))
      throw Error("Readiness input path changed at $" + pc.toString(16));
    pc = d.fall;
  }
}

export function checkBlockTables(rom) {
  checkReadyTest(rom);
  for (const [at, bytes] of [
    [0x150c, [0x30, 0x0f, 0x10]],
    [0x1562, [0x21, 3, 0x30, 0x15, ...replies]],
    [0x161a, [0x30, 0x15, 0x00]],
  ]) {
    if (bytes.some((v, i) => rom[at + i] !== v))
      throw Error("Cassette directory changed at $" + at.toString(16));
  }
}

export const blockAlgorithms = {
  0x0115:
    "send $08 and $0F through command $0B to the selected device\nreport $63 (0143), selecting the CRT\nset tape_offline to one and return with both carries set",
  0x0122:
    "after the diagnostic, device 5 is still selected\ntape_offline ← 1\nACC ← 1 − 1, W1 ← 1, W2 ← 1\nreturn without reselecting device 8",
  0x09e8:
    "OUT ← ACC (payload byte or final sum)\nB0 ← old IN\nsend command 9 to device 8\ncall poll_transfer_status before returning",
  0x14de:
    "limit ← ACC, clear A5…A7\nwhile A5 < limit\n  increment A7 until it wraps, advancing A6 on each wrap\n  when A6 wraps, advance A5\nreturn ACC = 0, W1 = W2 = 0\nincluding RET, retire 9 + 393990 × limit instructions",
  0x1500:
    "tape_retries ← 0\nif BF = $10 call read_or_verify_block with zero\nif BF = $11 enter prepare_record\non return with W1 set, repeat the same operation",
  0x1517:
    "protected ← (IN from command $0F) & $10\nif protected ≠ 0, report $64 (0144) and go to keyboard_poll\notherwise send motion 4 to start writing",
  0x1538:
    "if W1 return to the keyboard\nif block_page = $10 send block_sum\nelse PAGE ← block_page, transfer_byte ← RAM[PAGE:block_offset]\ncall update_transfer_sum before sending the saved byte",
  0x154d:
    "ignore W1 after the checksum, use ACC + 1 as the delay count\nsend stop write to the current device (5 after 0143, otherwise 8)\nignore the stop reply\ncall read_or_verify_block with one",
  0x155b:
    "B0 ← initiating reply, or zero on a busy retry\ncheck drive_flags via $0F\nif ready, send command 4 and select its status slot\nRAM[$0020] is this same B0",
  0x1562:
    "status ← ACC & 3\n0 → report 0143 at $156A\n1 → clear ACC and repeat at $155B\n2 → clear W1 at $156F and leave data in IN\n3 → set W1 at $156C and return failure",
  0x158f:
    "take IN from the last successful command 4\ntransfer_byte ← IN\nif the page has reached $10 use this as the checksum",
  0x1591:
    "if block_page = $10 go to finish_transfer_block\nPAGE ← block_page, ACC ← 0\nif verify_only = 0 store transfer_byte at PAGE:block_offset\nelse fail if RAM[PAGE:block_offset] ≠ transfer_byte\nadvance only after a store or an equal comparison",
  0x15ac:
    "difference ← byte(transfer_byte − block_sum)\nsubtract 1 from difference\nif no full borrow go to fail_block_request\nelse return success with W1 and W2 clear",
  0x15ba:
    "if A3 = 1 end after 0143\nif tape_retries = 2 stop playback and print 0145\nelse increment tape_retries and return with W1 set\npreviously loaded RAM remains changed",
  0x15ce:
    "if block_page = 0 and block_offset = $17, set block_offset to $1F\nblock_sum ← byte(block_sum + transfer_byte)\nblock_offset ← byte(block_offset + 1)\nadvance block_page only on full carry",
  0x1f3a:
    "if drive_flags & 2 skip the rewind\nelse send motion $0F and wait for bit 3 to clear\nsettle for one interval before checking ready again",
  0x1f47:
    "moving ← (IN from $0F) & 8\nif moving ≠ 0 poll again\notherwise start the settling delay",
  0x1f55:
    "drive_flags ← IN after $0F on the selected device\nif drive_flags & 1 return with W1 clear\notherwise call report_tape_offline and set A3 to one\nafter 0143 the CRT leaves the cleared IN latch at zero",
  0x1f5e:
    "OUT ← ACC, B0 ← old IN\nsend command $0B without changing devices\nB0 ← reply, ACC ← 0\nreturn with IO flags intact",
};

export function checkBlock(steps, i, ram, check) {
  const at = (n) => steps[i + n],
    row = at(0),
    pc = row[0],
    acc = row[3] & 255;
  const to = (n, dest) => at(n)[1] === dest;
  const w = (n, a, v) =>
    at(n).at(-5) === 1 && at(n).at(-4) === a && at(n).at(-1) === v;
  const read = (n, a) =>
    at(n).at(-5) === 0 && at(n).at(-4) === a && at(n).at(-1) === ram[a];
  const cmd = (n, k, device = 8) =>
    at(n)[2] === 5 && at(n)[7] === device && (at(n)[3] & 255) === k;
  // A3 records the earlier diagnostic. It does not select the device.
  const recipient = ram[27] === 1 ? 5 : 8;
  const byte = ram[28],
    sum = ram[29],
    page = ram[30],
    offset = ram[31],
    address = page * 256 + offset;
  switch (pc) {
    case 0x0115:
      check(
        !acc &&
          cmd(5, 11, recipient) &&
          at(5)[9] === 8 &&
          cmd(13, 11, recipient) &&
          at(13)[9] === 15 &&
          (at(17)[3] & 255) === 0x63 &&
          to(17, 0x0d82),
      );
      return;
    case 0x0122: {
      let n = -1;
      while (i + n > 0 && !cmd(n, 0, 5)) {
        if (at(n)[2] === 5) check(at(n)[7] === 5 && (at(n)[3] & 255) !== 0);
        n--;
      }
      check(
        cmd(n, 0, 5) &&
          at(n)[0] === 0x0c1f &&
          at(n)[9] === 5 &&
          w(0, 27, 1) &&
          at(3)[2] === 2 &&
          (at(3)[4] & 1023) === 768,
      );
      return;
    }
    case 0x09e8:
      check(row[9] === acc && cmd(3, 9) && at(3)[9] === acc && to(4, 0x155b));
      return;
    case 0x14de: {
      const ret = at(8 + 393990 * acc);
      check(
        w(0, 28, acc) &&
          w(1, 29, 0) &&
          w(2, 30, 0) &&
          w(3, 31, 0) &&
          ret[0] === 0x14e7 &&
          ret[2] === 2 &&
          (ret[4] & 1023) === 0,
      );
      return;
    }
    case 0x1500:
      check(
        !acc &&
          w(0, 24, 0) &&
          [16, 17].includes(ram[47]) &&
          to(3, ram[47] === 16 ? 0x1506 : 0x150f),
      );
      return;
    case 0x1517:
      check(
        cmd(-2, 15) && at(-2)[8] === acc && to(1, acc & 16 ? 0x151b : 0x1521),
      );
      if (acc & 16) check((at(3)[3] & 255) === 0x64 && to(3, 0xd82));
      return;
    case 0x1538:
      check(to(0, row[3] & 256 ? 0x150c : 0x153a));
      if (!(row[3] & 256)) {
        check(page <= 16 && to(3, page === 16 ? 0x154a : 0x153f));
        if (page < 16)
          check(read(6, address) && w(7, 28, ram[address]) && to(8, 0x15ce));
      }
      return;
    case 0x154d: {
      // ADDK, CALL, then the whole one-interval delay through its RET.
      const stop = 2 + 9 + 393990;
      check(
        at(-1)[0] === 0x09ef &&
          (row[3] & 1023) === (ram[27] ? 768 : 0) &&
          (row[4] & 1023) === 1 &&
          to(1, 0x14de) &&
          to(stop, 0x1f5e) &&
          cmd(stop + 4, 11, recipient) &&
          at(stop + 4)[9] === 0 &&
          to(stop + 8, 0x1572) &&
          (at(stop + 8)[3] & 255) === 1,
      );
      return;
    }
    case 0x155b: {
      const busy = at(-1)[0] === 0x1564;
      check(
        (busy
          ? at(-1)[7] === 0x1567 && !acc
          : at(-2)[2] === 5 && acc === (at(-2)[4] & 255)) &&
          w(0, 32, acc) &&
          to(1, 0x1f51),
      );
      return;
    }
    case 0x1562: {
      const status = acc & 3,
        low = replies[status];
      check(
        cmd(-1, 4) &&
          at(1)[7] === 0x1566 + status &&
          at(1)[8] === low &&
          to(1, 0x1500 + low) &&
          !(at(1)[4] & 255),
      );
      if (status === 2) check((at(2)[4] & 1023) === 0);
      if (status === 0) check(to(2, 0x115));
      if (status === 3) check((at(3)[4] & 1023) === 768);
      return;
    }
    case 0x158f:
      check(cmd(-6, 4) && (at(-6)[4] & 3) === 2 && w(1, 28, at(-6)[8]));
      return;
    case 0x1591:
      check(!acc && page <= 16 && to(2, page === 16 ? 0x15a8 : 0x1596));
      if (page === 16) return;
      check(
        at(4)[4] >> 11 === page &&
          ram[26] <= 1 &&
          to(6, ram[26] ? 0x159b : 0x15a4),
      );
      if (ram[26])
        check(
          read(7, address) && to(10, ram[address] === byte ? 0x15a0 : 0x156c),
        );
      else check(w(8, address, byte) && to(9, 0x15a0));
      return;
    case 0x15ac:
      check(
        !acc &&
          (at(1)[4] & 255) === ((byte - sum) & 255) &&
          to(3, byte === sum ? 0x15b1 : 0x156c),
      );
      if (byte === sum) check(!(at(3)[4] & 768));
      return;
    case 0x15ba:
      check(!acc && ram[27] <= 1 && to(1, ram[27] ? 0x156f : 0x15bd));
      if (!ram[27]) {
        check(ram[24] <= 2 && to(4, ram[24] === 2 ? 0x15c6 : 0x15c2));
        if (ram[24] < 2) check(w(6, 24, ram[24] + 1) && to(7, 0x156c));
      }
      return;
    case 0x15ce: {
      const skip = address === 23,
        advance = skip ? 32 : (offset + 1) & 255;
      const n = page ? 2 : skip ? 7 : 5;
      check(
        !acc &&
          page < 16 &&
          to(1, page ? 0x15d9 : 0x15d1) &&
          (!skip || w(6, 31, 31)) &&
          w(n + 2, 29, (sum + byte) & 255) &&
          w(n + 4, 31, advance) &&
          to(n + 5, advance ? 0x15e0 : 0x15e1),
      );
      if (!advance) check(w(n + 7, 30, page + 1));
      return;
    }
    case 0x1f3a:
      check(!acc && to(2, ram[25] & 2 ? 0x1f4b : 0x1f3f));
      return;
    case 0x1f47:
      check(
        cmd(-2, 15) && acc === at(-2)[8] && to(1, acc & 8 ? 0x1f43 : 0x1f4b),
      );
      return;
    case 0x1f55:
      check(
        cmd(-2, 15, recipient) &&
          (recipient !== 5 || (!acc && (at(-2)[4] & 511) === 258)) &&
          acc === at(-2)[8] &&
          w(0, 25, acc) &&
          to(3, acc & 1 ? 0x1f5d : 0x1f5b),
      );
      return;
    case 0x1f5e:
      check(
        [0, 4, 8, 12, 15].includes(acc) &&
          row[7] === recipient &&
          row[9] === acc &&
          cmd(3, 11, recipient) &&
          at(3)[9] === acc &&
          w(4, 32, at(3)[4] & 255) &&
          at(5)[4] >> 8 === at(3)[4] >> 8,
      );
      return;
  }
}
