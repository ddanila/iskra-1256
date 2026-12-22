// Exercise the same cold-start inputs as the DAC coverage panel.
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const runs = JSON.parse(readFileSync("firmware/audit-runs.json", "utf8"));
const readings = JSON.parse(readFileSync("firmware/trainer-replays.json", "utf8"));
const printing = JSON.parse(readFileSync("firmware/p7-printer-replays.json", "utf8"));
const commands = Object.assign({}, ...["quotient", "scientific"].map(group =>
  JSON.parse(readFileSync(`firmware/p7-${group}-replays.json`, "utf8"))
));
const p7Ids = new Set(runs.p7.map(r => r.id));
for (const name of Object.keys(printing)) assert.ok(p7Ids.has(name), name);
for (const name of Object.keys(commands)) assert.ok(p7Ids.has(name), name);
const trainerIds = new Set(runs.trainer.map(r => r.id));
for (const name of Object.keys(readings)) assert.ok(trainerIds.has(name), name);
const { p12Blocks, p12Ends } = JSON.parse(readFileSync("build/firmware-audit/trainer.json"));
const recorded = new Map();
const wasm = await WebAssembly.compile(readFileSync("build/browser/iskra.wasm"));
const { screenGlyphs } = JSON.parse(readFileSync("build/browser/machine.json"));
function visibleRows(cpu) {
  const cells = Buffer.from(cpu.memory.buffer, cpu.cells(), 1024);
  return Array.from({length: cpu.height()}, (_, y) =>
    Array.from(cells.subarray(y*64, y*64 + cpu.width()), b => screenGlyphs[b]).join("").trim()
  );
}
function visibleLines(cpu) { return visibleRows(cpu).filter(Boolean); }
function fieldLines(output) {
  // The transcript uses ASCII for the currency sign and Cyrillic hard sign.
  return output.flatMap(line => line.split("\n"))
    .map(line => line.replaceAll("$", "¤").replaceAll("_", "Ъ").trim()).filter(Boolean);
}
for (const [image, sessions] of Object.entries(runs)) {
  // A regenerated search can put the loads before their source recordings.
  const saves = (run) => Object.hasOwn(p12Blocks, run.id);
  for (const run of [...sessions.filter(saves), ...sessions.filter(run => !saves(run))]) {
    const { exports: cpu } = await WebAssembly.instantiate(wasm);
    cpu._initialize();
    let input = Buffer.alloc(0);
    if (run.p12) {
      const { loadFrom, badChecksum, flipBit, xorByte, bytePolls, rewindPolls, badFrame, lossAt,
        disconnectAfter, atBeginning, protectedMedia } = run.p12;
      if (loadFrom) {
        // Use the previous browser's actual RECORD in a fresh instance.
        // The negative control must leave that recording untouched.
        input = Buffer.from(recorded.get(loadFrom));
        if (badChecksum) input[input.length - 1]++;
        if (xorByte) {
          const {mask,offset} = xorByte;
          assert.ok(!badChecksum && !flipBit && Number.isInteger(mask) && mask > 0 &&
            mask <= 255 && Number.isInteger(offset) && offset >= 0 && offset < input.length-1, run.id);
          input[offset] ^= mask;
        }
        if (flipBit) {
          assert.ok(!badChecksum && Number.isInteger(flipBit.bit) && flipBit.bit >= 0 &&
            flipBit.bit < 8 && Number.isInteger(flipBit.offset) && flipBit.offset >= 0 &&
            flipBit.offset < input.length - 1, run.id);
          input[flipBit.offset] ^= 1 << flipBit.bit;
        }
      }
      assert.equal(cpu.mount_p12(input.length, bytePolls, rewindPolls, badFrame,
        lossAt, disconnectAfter, atBeginning, protectedMedia), 0);
      Buffer.from(cpu.memory.buffer, cpu.tape_data(), input.length).set(input);
    }
    if (run.disconnected) cpu.attach_cassette(0);
    if (run.printerDisconnected) cpu.attach_printer(0);
    if (run.daro) {
      const { resetPolls, bytePolls, paperOut } = run.daro;
      cpu.printer_handshake(resetPolls, bytePolls, Number(paperOut));
    }
    cpu.trainer_mode(Number(image === "trainer"));
    cpu.adc_demo(Number(!!run.adc));
    assert.equal(cpu.configure(run.ramKiB), 0);
    const example = image === "trainer" && readings[run.id];
    for (const [index, key] of ["", ...run.contacts].entries()) {
      if (example?.outputBeforeDisplay && index === run.contacts.length) {
        assert.equal(key, "53", run.id);
        const field = fieldLines(example.outputBeforeDisplay);
        assert.deepEqual(visibleLines(cpu).slice(-field.length), field, run.id);
      }
      if (key === "reset") {
        assert.equal(image, "trainer");
        assert.equal(cpu.advance(-2, 0), 0, run.id);
        continue;
      }
      if (key.includes("@")) {
        assert.match(key, /^[0-9a-f]{2}@6000$/);
        assert.equal(image, "trainer");
        cpu.pace(1);
        assert.equal(cpu.slice(parseInt(key, 16), 0), 1, run.id);
        cpu.pace(0);
        assert.equal(cpu.advance(-4, 0), 0, run.id);
        continue;
      }
      const [code, delay] = key.split("+");
      assert.equal(cpu.advance(code ? parseInt(code, 16) : -1, Number(delay || 0)), 0, run.id);
    }
    const conversions = {
      "integer-real": ["A=1.50000", "!0017 STOP"],
      "integer-half": ["A=0.0", "!0017 STOP"],
      "integer-limit": ["!0104 ERROR"],
      "floor-limit": ["!0130 ERROR"],
    };
    const printer = image === "p7" && printing[run.id];
    if (image === "p7" && commands[run.id]) {
      const expected = fieldLines(commands[run.id].display.split("\r\n"));
      assert.deepEqual(visibleLines(cpu), expected, run.id);
    }
    if (run.p12) {
      const saved = p12Blocks[run.id];
      const fault = p12Ends[run.id];
      const block = Buffer.from(cpu.memory.buffer, cpu.tape_data(), cpu.tape_size());
      if (saved) {
        assert.equal(block.length, 4089);
        assert.equal(block.subarray(0, -1).reduce((a, b) => a + b, 0) & 255, block.at(-1));
        assert.equal(createHash("sha256").update(block).digest("hex"), saved.sha256);
        assert.deepEqual(block, Buffer.from(saved.hex, "hex"), run.id);
        recorded.set(run.id, Buffer.from(block));
      } else if (fault) {
        assert.deepEqual(run.p12, fault.p12, run.id);
        assert.deepEqual(block, recorded.get(fault.source).subarray(0, fault.accepted), run.id);
      } else assert.deepEqual(block, input, run.id);
      const { badFrame, disconnectAfter, lossAt } = run.p12;
      const end = fault ? fault.position : badFrame ? Math.max(0, badFrame - 2) :
        disconnectAfter || lossAt ? 0 : block.length;
      assert.equal(cpu.tape_position(), end, run.id);
    }
    if (printer || example?.paper !== undefined) {
      const expected = printer ? Buffer.from(printer.paperHex, "hex") : Buffer.from(example.paper, "ascii");
      const paper = Buffer.from(cpu.memory.buffer, cpu.print_data(), cpu.take_print());
      assert.deepEqual(paper, expected, run.id);
    }
    const quoted = run.id.startsWith("p7-quote-");
    const emptyName = run.id.startsWith("token-tail-");
    if (printer || example || run.p12 || quoted || emptyName || conversions[run.id] || run.id.startsWith("entier-") || run.id.startsWith("word-") || run.emptyTape || run.disconnected) {
      const lines = visibleLines(cpu);
      if (printer) {
        const expected = printer.display.split(/[\r\n]+/).map(s => s.trim()).filter(Boolean);
        assert.deepEqual(lines, expected, run.id);
      } else if (example?.diagnosticCount || example?.screenWidth) {
        if (example.screenWidth) assert.equal(cpu.width(), example.screenWidth, run.id);
        assert.deepEqual(visibleRows(cpu), example.output, run.id);
      } else if (example) {
        const expected = fieldLines(example.output);
        // A clear erases the entire old field, even when it came from
        // reaching the last CRT line in the middle of a DEBUG listing.
        const cleared = example.outputBeforeDisplay || example.cursorOutput?.some(op => op.clear);
        assert.deepEqual(cleared ? lines : lines.slice(-expected.length), expected, run.id);
      } else if (run.p12) {
        const { badFrame, badChecksum, lossAt } = run.p12;
        const ending = badChecksum ? ["!0145 ERROR", "A=12.0000", "!0017 STOP"] :
          [lossAt ? "!0143 ERROR" : badFrame ? "!0145 ERROR" : "!0022 END OF FILE"];
        assert.deepEqual(lines.slice(-ending.length), ending, run.id);
      } else if (emptyName) {
        // The text at the end of the walk is rotated by the spacing
        // in the source. PR was printed earlier and is off screen.
        const prefix = { pr: "", fd: "<", fe: "=", ff: ">" }[run.id.slice(-2)];
        assert.deepEqual(lines.slice(-2), [prefix + "FUNCTION )", "!0003 RUN"], run.id);
      } else if (quoted) {
        const echoed = {
          "p7-quote-close": 'TOЧT")',
          "p7-quote-short": 'TOЧTA"',
          "p7-quote-limit": 'TOЧTAM',
        };
        const code = run.id === "p7-quote-limit" ? 2 : 1;
        assert.deepEqual(lines.slice(-3), [
          '?1 ПEЧATЬ("' + echoed[run.id], "OШИБKA " + code, ":1",
        ], run.id);
      } else if (conversions[run.id]) {
        const expected = conversions[run.id];
        assert.deepEqual(lines.slice(-expected.length), expected);
      } else if (run.id.startsWith("entier-")) {
        const value = {"entier-tail":"13.0000", "entier-half":"-2.00000", "entier-whole":"-1.00000"};
        assert.deepEqual(lines.slice(-2), ["A=" + value[run.id], "!0017 STOP"]);
      } else if (run.id === "p7-string-rewind" || run.id.startsWith("fields-")) {
        const expected = run.id === "fields-pair" ? "TEST    TWO" : "TEST    OLD";
        assert.equal(lines.at(-2), run.id === "p7-string-rewind" ? "TEST" : expected);
        assert.equal(lines.includes("OШИБKA 46"), run.id === "fields-short");
        assert.equal(cpu.tape_size(), 512);
        assert.equal(cpu.tape_position(), 512);
        const tape = Buffer.from(cpu.memory.buffer, cpu.tape_data(), 512);
        assert.equal(createHash("sha256").update(tape).digest("hex"), run.tapeSha256);
      } else if (run.id === "cassette-record") {
        assert.equal(lines.at(-1), "!0145 ERROR");
        assert.equal(cpu.tape_size(), 256);
        assert.equal(cpu.tape_position(), 0);
        const zone = Buffer.from(cpu.memory.buffer, cpu.tape_data(), 256);
        assert.equal(createHash("sha256").update(zone).digest("hex"), run.zoneSha256);
      } else if (run.disconnected) {
        assert.equal(lines.at(-1), "!0143 ERROR");
        assert.equal(cpu.tape_size(), 0);
      } else if (run.id === "dictionary-eof") {
        assert.equal(lines.at(-1), "!0022 END OF FILE");
      } else if (image === "trainer") {
        assert.equal(lines.at(-1), run.id === "word-pause" ? "!0015 PAUSE" : "!0017 STOP");
      } else {
        const listing = lines.filter(line => /^[12] CTOП$/.test(line));
        assert.deepEqual(listing, run.id === "word-print" ? ["1 CTOП", "2 CTOП"] : ["1 CTOП"], run.id);
      }
    }
    const skipped = run.id === "jump-skipped" || run.id === "jump-short";
    if (skipped || run.id === "trap-1" || run.id === "jump-taken") {
      const cells = Buffer.from(cpu.memory.buffer, cpu.cells(), 1024);
      const screen = Array.from(cells, b => screenGlyphs[b]).join("");
      assert.ok(screen.includes("BЫПOЛHEH"), run.id);
      assert.equal(screen.includes("HE BЫПOЛHEH"), skipped, run.id);
    }
  }
  console.log(image, sessions.length, "discovery sessions reached keyboard waits in Wasm");
}
