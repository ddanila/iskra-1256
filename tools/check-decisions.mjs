// Independent multi-instruction expectations for firmware/decisions.md.
// Always evaluate register inputs before the first instruction in the group.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { callerConditions } from "./decision-proofs.mjs";
import { decode, expandRows, hex, replay } from "./reader.mjs";

const read = (file) => JSON.parse(readFileSync(file));
for (const image of ["p7", "trainer"]) {
  const data = read("build/semantic/" + image + ".json");
  const rom = Buffer.from(
    read("build/firmware-audit/" + image + ".json").rom,
    "hex",
  );
  const { starts } = read("build/asm/" + image + ".map.json");
  const code = Object.fromEntries(
    Object.entries(starts).map(([p, width]) => [p, decode(+p, rom, width)]),
  );
  if (image === "trainer") {
    const { reader } = data;
    const prove = (changes = {}) => callerConditions(
      changes.rom || rom, code, changes.lines || reader.lines,
      changes.incoming || reader.incoming, { ...reader, ...changes },
    );
    const { claims, verify } = prove();
    assert.deepEqual(reader.conditions, claims);
    // Negative controls exercise the assumptions without adding a trace.
    const extra = { ...reader.incoming, [0x08d0]: [0x08c5, 0x08bf] };
    assert.throws(() => prove({ incoming: extra }), /new predecessor/);
    const flags = { ...reader.flags, [0x36cc]: [[0x20aa, 1]] };
    assert.throws(() => prove({ flags }), /changed flag evidence/);
    const lines = { ...reader.lines, [0x2560]: {
      ...reader.lines[0x2560], observed: [0x25df, 0x2562],
    } };
    assert.throws(() => prove({ lines }), /check paths/);
    const different = Buffer.from(rom);
    different[0x06c8] ^= 1;
    assert.throws(() => prove({ rom: different }), /instruction changed/);
    const ram = new Uint8Array(256);
    ram[27] = 2;
    ram[29] = 6;
    assert.throws(() => verify([0x0836, 0x0302, 1, 0], ram, code[0x0836]),
      /review product call|mode 2 and operation 6/);
  }
  const counts = new Map();
  for (const path of data.paths) {
    const { steps, keys } = expandRows(JSON.parse(
      gunzipSync(readFileSync("build/semantic/" + path.file)),
    ));
    replay(steps, code, rom, (i, ram, { pc }) => {
      const row = steps[i],
        acc = row[3] & 255;
      const at = (n) => steps[i + n];
      function check(ok) {
        assert.ok(ok, path.name + " #" + (i + 1) + " " + hex(pc));
        counts.set(pc, (counts.get(pc) || 0) + 1);
      }
      if (image === "p7") {
        switch (pc) {
          case 0x0e0f: {
            const value = (ram[25] - 1) & 255;
            check(
              !acc &&
                at(1).at(-4) === 25 &&
                at(1).at(-1) === value &&
                at(3).at(-4) === 34 &&
                at(3).at(-1) === value &&
                (at(3)[4] & 1023) === 0,
            );
            break;
          }
          case 0x1810:
            check(row.at(-1) === ((ram[28] & 240) | (acc & 15)));
            break;
          case 0x1811:
            check(
              !acc &&
                at(4)[0] === 0x1813 &&
                at(4)[1] === (ram[45] === 1 ? 0x1815 : 0x1817),
            );
            break;
          case 0x1819:
            check(!acc && at(1)[1] === (ram[27] < 16 ? 0x1832 : 0x181c));
            break;
          case 0x1845:
            check((row[4] & 1024) !== 0 && at(1)[1] === 0x21d1);
            break;
          case 0x21d1: {
            const samePage = ram[45] === ram[42],
              equal = samePage && ram[31] === ram[44];
            const branch = at(samePage ? 9 : 6);
            check(
              !acc &&
                row[1] === 0x2153 &&
                branch[0] === 0x21d3 &&
                branch[1] === (equal ? 0x21d5 : 0x21e5),
            );
            break;
          }
          case 0x226c:
            check(!acc && row[1] === 0x30c2);
            break;
          case 0x2270:
            check(!acc && at(2)[1] === (ram[25] ? 0x2276 : 0x2274));
            break;
        }
      } else {
        switch (pc) {
          case 0x2463: {
            const mode = ram[53];
            check(!acc && at(2)[1] === (mode & 15 ? 0x2473 : 0x2468));
            if (!(mode & 15))
              check(
                at(4).at(-1) === ram[102] &&
                  at(6).at(-1) === ram[103] &&
                  at(8).at(-4) === 53 &&
                  at(8).at(-1) === 1,
              );
            break;
          }
          case 0x250c:
            check(
              !acc &&
                at(1).at(-4) === 54 &&
                at(1).at(-1) === 1 &&
                at(2)[1] === 0x237f,
            );
            break;
          case 0x22d9: {
            const v = ram[71];
            check(!acc && at(2)[1] === (v < 32 ? 0x22ee : 0x22df));
            if (v >= 32)
              check(at(6)[1] === ((v & 192) === 128 ? 0x22e7 : 0x22d7));
            if ((v & 192) === 128)
              check(at(9)[1] === (v & 16 ? 0x22ee : 0x22ed));
            break;
          }
          case 0x0f18:
            check(!acc && row[7] === 0x0f1a && row[1] === 0x15f0);
            break;
          case 0x15f0:
            check(
              !acc && at(1)[1] === [0x15fa, 0x15fa, 0x15fd, 0x15f9][ram[49]],
            );
            break;
          case 0x2400:
            check(
              !acc &&
                at(1)[1] ===
                  [0x2409, 0x2414, 0x241e, 0x2418, undefined, 0x2428][ram[24]],
            );
            break;
        }
      }
    }, keys);
  }
  assert.equal(counts.size, image === "p7" ? 8 : 6);
  for (const [pc, n] of counts)
    console.log(image, hex(pc), n, "predictions checked");
}
