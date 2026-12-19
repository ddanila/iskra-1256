// Predict the execution class and the result of reading shared bytes
// before looking at the recorded destination or memory write.
const classes = [
  0xbe, 0xbe, 0xbf, 0xc0, 0x2b, 0xbd, 0x2b, 0x2b, 0xc6, 0xc9, 0xca, 0xcb, 0xd0,
  0xd1, 0xd2, 0x2b,
];
const markers = [0xd0, 0x9e, 0xa2, 0x4c, 0xec];
const operands = [
  0x41, 0x41, 0x39, 0x57, 0x6c, 0x75, 0x75, 0x75, 0x75, 0x69, 0x0b, 0x79, 0x30,
  0x88, 0x24, 0x34,
];
const priorities = [
  1, 12, 12, 12, 12, 1, 1, 1, 12, 1, 11, 1, 1, 10, 1, 10, 1, 1, 1, 1, 1, 2, 2,
  1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 8, 1, 1, 1, 1, 0, 1, 10, 9, 8, 9, 8, 8, 1,
  1, 1, 1, 0, 3, 4, 5, 6, 7, 1, 1, 8, 2, 8, 0,
];

export function checkPositionTables(rom) {
  for (const [pc, bytes] of [
    [0x2919, [0x30, 0x29, ...classes]],
    [0x372f, [0x23, 0x6a]],
    [0x3832, [0x30, 0x35, ...markers]],
    [0x38b3, [0x2f, 9, 0x24, 0x38]],
    [0x3900, priorities],
    [0x397a, [0x30, 0x38, ...operands]],
  ])
    if (bytes.some((v, i) => rom[pc + i] !== v))
      throw Error("Changed execution or priority table at " + pc.toString(16));
}

export const positionAlgorithms = {
  0x2919:
    "class ← RAM[$40] >> 4\nA4 already holds RAM[$40] & 15\nslot ← $291B + class\nACC ← 0\njump to $2900 + ROM[slot]\nclasses 9 through E read the stores at $2924…$2929",
  0x2924:
    "enter with ACC = 0 from $38B4\nB9, BA, BB ← 0\nA0.low, A1.low, A2.low ← 0\nleave the high digits and both flags alone\nnext fetch is $292A (unlisted $2B)",
  0x3501:
    "PAGE ← 0 from ACC\nACC ← RAM[$47] = $0F\nread $01 at $3506 + $0F\nDISPATCH clears ACC and re-enters $3501",
  0x3730:
    "enter with ACC = 0 from $3788\nACC ← byte(0 − 3) = $FD, clear both carry flags\ncall append_pair with $FD\nuse page zero bytes $FD and $FE",
  0x3832:
    "offset ← ROM[$3834 + ACC]\nACC ← 0\njump to $3500 + offset\nindex 2 gives STOP, index 4 reads the ST.H opcode",
  0x3838:
    "enter with A4 = 9 and PAGE = 0\nRAM[9] ← RAM[9] & $0F\nACC remains zero\ncontinue at $3839 to test expression_flags",
  0x38b4:
    "take $09 from the preceding JMP and $24 from the next ADD\npush $38B6 on the circular stack\njump to (BANK << 13) | $0924\nbank one enters the class directory at $2924",
  0x394d:
    "index ← RAM[$47]\nACC ← ROM[$3900 + index]\nstore ACC at $43 before comparing with the stacked operator\nfor $DF, index $3F supplies zero",
  0x397a:
    "digit ← RAM[$34]\nslot ← $397C + digit\nACC ← 0\njump to $3800 + ROM[slot]\ndigit E reads the ADD opcode at $398A",
};

export function checkPosition(steps, i, ram, check) {
  const row = steps[i],
    pc = row[0],
    acc = row[3] & 255,
    after = row[4] & 255;
  const at = (n) => steps[i + n];
  function dispatch(index, base, page, entries) {
    check(
      acc === index &&
        index < entries.length &&
        row[7] === base + index &&
        row[8] === entries[index] &&
        row[1] === page + entries[index] &&
        after === 0,
    );
  }
  switch (pc) {
    case 0x2919:
      check(ram[28] === (ram[0x40] & 15) && ram[0x52] === ram[0x40] >> 4);
      return dispatch(ram[0x40] >> 4, 0x291b, 0x2900, classes);
    case 0x3832:
      return dispatch(acc, 0x3834, 0x3500, markers);
    case 0x394d:
      check(
        acc === ram[0x47] &&
          row[7] === 0x3900 + acc &&
          after === priorities[acc] &&
          row[1] === 0x394e &&
          at(1).at(-4) === 0x43 &&
          at(1).at(-1) === priorities[acc],
      );
      return;
    case 0x397a:
      return dispatch(ram[0x34], 0x397c, 0x3800, operands);
    case 0x3501:
      check(
        acc === 0 &&
          ram[0x47] === 15 &&
          row[4] >> 11 === 0 &&
          at(1)[0] === 0x3502 &&
          at(2)[7] === 0x3515 &&
          at(2)[1] === pc,
      );
      return;
    case 0x3730:
      check(acc === 0 && (row[4] & 1023) === 253 && at(1)[1] === 0x2244);
      for (const [delta, a] of [
        [4, 253],
        [35, 254],
      ])
        check(at(delta).at(-4) === a && at(delta).at(-1) === ram[a]);
      return;
    case 0x38b4:
      check(
        row[3] >> 10 === 1 &&
          row[2] === 1 &&
          row[6] === ((row[5] + 1) & 15) &&
          row[1] === 0x2924 &&
          acc === 0,
      );
      return;
    case 0x2924:
      for (let n = 0; n < 6; n++) {
        const a = n < 3 ? 0x29 + n : 0x18 + n - 3,
          mask = n < 3 ? 255 : 15,
          r = at(n);
        check(
          acc === 0 &&
            r[0] === pc + n &&
            r[1] === pc + n + 1 &&
            row[3] === r[4] &&
            r.at(-4) === a &&
            r.at(-3) === mask &&
            r.at(-1) === (ram[a] & ~mask),
        );
      }
      return;
    case 0x3838:
      check(
        acc === 0 &&
          row[3] >> 11 === 0 &&
          ram[28] === 9 &&
          row.at(-4) === 9 &&
          row.at(-3) === 240 &&
          row.at(-1) === (ram[9] & 15) &&
          row[1] === 0x3839 &&
          after === 0,
      );
  }
}
