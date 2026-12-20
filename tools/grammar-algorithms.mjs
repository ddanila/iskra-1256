// Procedure names belong in the assembly. These are the physical readers
// in selector order. Check the full path, including the intervening RET.
const readers = [
  0x16c6, 0x1744, 0x183a, 0x192f, 0x1ac5, 0x1bdd, 0x1ca3, 0x1d20, 0x1e5e,
  0x1f34,
];
const hex = (n) => "$" + n.toString(16).toUpperCase();
export const grammarAlgorithms = {
  0x2a00:
    "B6 ← expression_mode\nindex ← byte(workspace_offset + $60)\nread $2A09 + index for the $A0…$B8 actions\nclear ACC and enter page $2C at the selected offset",
  0x2ce0:
    "if ACC = 1 append the argument and pointer thirteen via $2DF6\nelse dispatch current_byte through $2D04…$2D13",
  0x2ce8:
    "read $2CEA + ACC\n0 reports a position, 1 compares attributes\n2 checks a class, 3 resolves a name, 4 closes a scope\nclear ACC and enter page $2E",
  0x1647:
    "offset ← byte(ACC + RAM[$69])\nB0 ← offset, page ← RAM[$68]\nread the selector at $1600 + byte($4E + page)\nfor pages 0…9 call the TABLE on ROM page $16 + page\n  return its byte with both flags clear and the cursor unchanged\nafter a payload fault, $11 enters $163B and $0E enters $1680",
  0x1680:
    "after the damaged COMMON return, ACC ← low(A1) = 9\ncall $00B0 with A2 = $68, bypassing $00AF\nA2 ← $70, $62, $5C and finally $56\nwith ACC zero, call $0000 and leave $1685 on the stack\nclear the display and wait inside $1603",
};
for (const [page, site] of readers.entries()) {
  const selector = 0x1658 + 4 * page;
  grammarAlgorithms[selector] =
    "DISPATCH cleared ACC\nadd B0, clearing both carries\ncall " +
    hex(site) +
    "\nreturn to the grammar caller with the byte in ACC";
  grammarAlgorithms[site] =
    "index ← ACC\nACC ← ROM[" +
    hex(site & 0xff00) +
    " + index]\nkeep W1 and W2\nreturn via " +
    hex(selector + 3);
}
export function checkGrammar(steps, i, ram, check, rom) {
  const at = (n) => steps[i + n];
  const [pc, , , state] = at(0);
  const acc = state & 255;
  if (pc === 0x2a00) {
    const index = (ram[74] + 96) & 255;
    check(
      !acc &&
        at(1).at(-4) === 38 &&
        at(1).at(-1) === ram[56] &&
        index < 25 &&
        at(4)[7] === 0x2a09 + index &&
        at(4)[1] === 0x2c00 + rom[0x2a09 + index] &&
        !(at(4)[4] & 255),
    );
    // The four entry points into the ADDK chain occur out of index order.
    const hops = { 17: 4, 18: 3, 23: 2, 24: 1 }[index];
    if (hops)
      check(at(5 + hops)[0] === 0x2ce8 && (at(5 + hops)[3] & 255) === hops);
    return;
  }
  if (pc === 0x2ce0) {
    check(
      acc < 2 &&
        at(0)[7] === 0x2ce2 + acc &&
        at(0)[1] === (acc ? 0x2df6 : 0x2d00),
    );
    if (!acc) {
      const slot = 0x2d04 + ram[71];
      check(
        ram[71] < 16 && at(2)[7] === slot && at(2)[1] === 0x2d00 + rom[slot],
      );
    }
    return;
  }
  if (pc === 0x2ce8) {
    const entries = [0x2ef5, 0x2ee0, 0x2ec5, 0x2e80, 0x2e08];
    check(
      acc < entries.length &&
        at(0)[1] === entries[acc] &&
        at(0)[7] === 0x2cea + acc &&
        !(at(0)[4] & 255),
    );
    return;
  }
  if (pc === 0x1647) {
    const selector = ram[0x68];
    const off = (ram[0x69] + acc) & 255;
    check(
      at(1).at(-4) === 0x20 &&
        at(1).at(-1) === off &&
        at(3)[7] === 0x1600 + ((0x4e + selector) & 255),
    );
    if (selector === 0x11) {
      // The RET at $165F supplies the offset to BANK. Both physical
      // writes are observable even though neither changes the value.
      check(at(3)[1] === 0x163b && at(3)[8] === 0x3b &&
            at(4)[3] === 0 && at(5)[1] === 0x20a2 && at(5)[3] === 1024);
      for (const [j, address] of [[19, 0x66], [25, 0x67]]) {
        const row = at(j);
        check(row.at(-5) === 1 && row.at(-4) === address &&
              row.at(-2) === ram[address] && row.at(-1) === ram[address]);
      }
      check(at(26)[1] === 0x163e && at(27)[4] === 1024 &&
            at(27)[6] === ((at(0)[5] + 15) & 15));
      return;
    }
    if (selector === 14) {
      check(at(3)[1] === 0x1680 && at(3)[8] === 128 && at(3)[4] === 0);
      return;
    }
    check(selector < readers.length);
    const pos = 0x1600 + 256 * selector + off;
    check(
      at(3)[1] === 0x1658 + 4 * selector &&
        at(5)[1] === readers[selector] &&
        at(6)[7] === pos &&
        (at(8)[4] & 1023) === rom[pos] &&
        at(8)[6] === ((at(0)[5] + 15) & 15),
    );
    return;
  }
  if (pc === 0x1680) {
    check(!state && ram[25] === 0x69 && ram[26] === 0x68 &&
          at(1)[1] === 0xb0 && at(1)[3] === (ram[25] & 15));
    const sum = (ram[26] + (ram[25] & 8)) & 255;
    let value = sum;
    for (const n of [4, 15, 19, 23]) {
      if (n > 4) value = (value - (n === 15 ? 2 * (sum >> 4) : 6)) & 255;
      check(at(n)[0] === (n === 4 ? 0xb3 : 0xca) && at(n).at(-5) === 1 &&
            at(n).at(-4) === 26 && at(n).at(-1) === value);
      if (n > 4) check(at(n+1)[1] === (n === 23 ? 0xcd : 0xc7));
    }
    check(at(25)[1] === 0x1683 && at(25)[4] === 768 && at(26)[1] === 0 &&
          at(26)[6] === ((at(0)[5] + 1) & 15) && at(29)[1] === 0x1640 &&
          at(85)[0] === 0xc38 && at(85)[7] === 5 && at(85)[9] === 3);
    return;
  }
  if (pc >= 0x1658 && pc <= 0x167c) {
    const site = readers[(pc - 0x1658) >> 2];
    check(
      !acc &&
        (at(0)[4] & 1023) === ram[32] &&
        at(1)[1] === site &&
        at(2)[7] === (site & 0xff00) + ram[32] &&
        at(3)[1] === pc + 3 &&
        at(4)[2] === 2,
    );
    return;
  }
  const pos = (pc & 0xff00) + acc;
  check(
    at(0)[7] === pos &&
      (at(0)[4] & 255) === rom[pos] &&
      (at(0)[4] & 768) === (state & 768) &&
      at(1)[1] === 0x165b + 4 * ((pc >> 8) - 0x16),
  );
}
