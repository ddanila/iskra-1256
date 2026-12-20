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
    "offset ← byte(ACC + RAM[$69])\nB0 ← offset\npage ← RAM[$68]\nread the selector at $164E + page\nfor pages 0…9 call the TABLE on ROM page $16 + page\nreturn its byte with both flags clear and the cursor unchanged",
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
    if (selector >= readers.length) return;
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
