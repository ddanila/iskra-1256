// Compare every browser example at each input wait with the native terminal.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';
import { readFileSync, writeFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
const read = path => readFileSync(new URL('../build/' + path, import.meta.url));
const { programs, screenGlyphs: glyphs } = JSON.parse(read('browser/machine.json'));
const { instance: { exports: cpu } } = await WebAssembly.instantiate(read('browser/iskra.wasm'));
cpu._initialize();
const native = fileURLToPath(new URL('../build/bosgi/reference', import.meta.url));
const inputs = [], outputs = [];
let comparisons = 0;
const render = promisify(execFile);
async function compare() {
  // Drain raster output while feeding the next screen. Either pipe can fill.
  const result = render(native, {encoding: 'buffer', maxBuffer: 2**21});
  result.child.stdin.end(Buffer.concat(inputs));
  const { stdout } = await result;
  assert.ok(stdout.equals(Buffer.concat(outputs)), 'native/Wasm raster at frame ' + comparisons);
  inputs.length = outputs.length = 0;
}
async function raster(cursor) {
  const w = cpu.width();
  const cells = new Uint8Array(cpu.memory.buffer, cpu.cells(), 1024);
  inputs.push(Buffer.from([w, cpu.x(), cpu.y(), cursor]), Buffer.from(cells));
  const offset = cpu.raster(cursor);
  outputs.push(Buffer.from(new Uint8Array(cpu.memory.buffer, offset, w*cpu.height()*12)));
  ++comparisons;
  if (outputs.length === 96) await compare();
}
for (const { id, contacts, ramKiB = 4, printer, adc, rally } of programs) {
  cpu.rally_mode(Number(!!rally));
  cpu.adc_demo(adc ? 1 : 0);
  assert.equal(cpu.configure(ramKiB), 0);
  assert.equal(cpu.mount(0), 0); // a blank cassette, as in the exhibit
  const frames = JSON.parse(read('compatibility/' + id + '/screens.json'));
  assert.equal(frames.length, contacts.length + 1, id);
  for (const [i, token] of ['', ...contacts].entries()) {
    const [code, delay] = token.split('+');
    assert.equal(cpu.advance(code ? parseInt(code, 16) : -1, Number(delay || 0)), 0, id);
    await raster(1);
    const frame = frames[i];
    assert.deepEqual([cpu.x(), cpu.y()], frame.cursor, id);
    assert.deepEqual([cpu.width(), cpu.height()], [frame.width, frame.height], id);
    for (let y = 0; y < cpu.height(); y++) {
      const row = new Uint8Array(cpu.memory.buffer, cpu.cells()+64*y, cpu.width());
      assert.equal(Array.from(row, b => glyphs[b]).join('').trimEnd(), frame.rows[y], id);
    }
  }
  const length = cpu.take_print();
  if (printer) {
    const paper = new Uint8Array(cpu.memory.buffer, cpu.print_data(), length);
    assert.deepEqual(Buffer.from(paper), read('compatibility/' + id + '/device12.bin'), id);
  }
}
cpu.rally_mode(0);
cpu.adc_demo(0);
assert.equal(cpu.configure(4), 0);
console.log('Native screen and cursor match for', programs.length, 'sessions');

// S108 follows the reset vector while preserving stored lines and data.
function type(keys) {
  for (const key of keys) assert.equal(cpu.advance(key, 0), 0);
  const bytes = new Uint8Array(cpu.memory.buffer, cpu.cells(), 16*64);
  return Array.from(bytes, b => glyphs[b]).join('');
}
type([-1, 0x53, 5, 0x21, 0x3a, 0, 0, 0x51, 3, 7, 0x21, 0x3a, 0, 0, 0x51]);
assert.equal(type([-2]).trim(), ':');
assert.match(type([0x3a, 0, 0, 0x21, 0x3a, 0, 1, 0x51]), /37\.000000/);
assert.match(type([0x4c, 0x51, 0x3a, 0, 0, 0x21, 0x3a, 0, 1, 0x51]), /5\.0000000/);

// A real keyboard interrupt during flight must reverse the rally. The
// listing polls asynchronously, so a scripted wait for the next serve
// alone would only test a miss.
const pong = programs.find(p => p.id === 'pong');
cpu.rally_mode(1);
type([-1, ...pong.contacts.map(t => parseInt(t, 16))]);
assert.equal(cpu.rally_idle(), 1);
cpu.pace(1);
let hit = false, returned = false;
for (let i=0; i<250; ++i) {
  const running = cpu.slice(i ? -3 : 1, 0);
  const x = type([]).indexOf('*') % 64;
  if (!hit && x >= 53) hit = !!cpu.return_key();
  if (hit && x > 0 && x < 30) returned = true;
  if (!running) break;
  assert.equal(running, 1);
}
assert.ok(hit && returned && cpu.rally_idle());
assert.match(type([]), /0:  1/);
cpu.pace(0);
cpu.rally_mode(0);

// Replace the generator's timed stop with an interactive ОСТАН.
const generator = programs.find(p => p.id === 'library-09').contacts;
type([-1, ...generator.slice(0, -1).map(token => parseInt(token, 16))]);
assert.equal(cpu.slice(0x51, 0), 1);
let status = cpu.slice(-4, 0);
while (status === 1) status = cpu.slice(-3, 0);
assert.equal(status, 0);
assert.match(type([]), /OCTAHOB/);

// Produce a logical cassette with the firmware, then verify a fresh boot
// can load it without replaying the source program's keyboard contacts.
const island = programs.find(p => p.id === 'treasure-island');
const { keys } = JSON.parse(read('browser/machine.json'));
// Use the final СЧЕТ contact pair as the end of the editor session.
const run = island.contacts.lastIndexOf('4c');
assert.equal(island.contacts[run + 1], '51');
assert.equal(cpu.mount(0), 0);
type([-1, ...island.contacts.slice(0, run).map(t => parseInt(t, 16)),
  keys.ВЫВОД, keys.П, keys['('], keys[','], keys[')'], 0x51]);
const size = cpu.tape_size();
assert.ok(size >= 512 && size % 256 === 0);
const bytes = new Uint8Array(cpu.memory.buffer, cpu.tape_data(), size).slice();
assert.equal(cpu.mount(size), 0);
const field = type([-1, keys.ВВОД, keys.П, keys['('], keys[','], keys[')'], 0x51,
  keys.СЧЕТ, 0x51, 1, 2, 3, 0x51]);
assert.ok(field.startsWith('*') && field.includes('Ж KЛAД Ж'));
writeFileSync(new URL('../build/browser/island.tap', import.meta.url), bytes);
console.log('Treasure Island cold-loaded from', size / 256, 'zones');

// Same instance, two ROM configurations. No precomputed output enters the CPU.
const { trainer } = JSON.parse(read('browser/machine.json'));
cpu.trainer_mode(1);
for (const { id, contacts } of [...trainer.programs, ...trainer.exercises]) {
  const screen = type([-1, ...contacts.map(key => parseInt(key, 16))]);
  await raster(0);
  await raster(1);
  assert.match(screen, /!0017 STOP/, id);
  assert.doesNotMatch(screen, /ERROR|BUST/, id);
  console.log(id, screen.trim().slice(-135));
}
cpu.trainer_mode(0);
assert.equal(type([-1]).trim(), ':');
if (outputs.length) await compare();
console.log('Native and Wasm raster match for', comparisons, 'frames');
