// Compare every browser example at each input wait with the native terminal.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
const read = path => readFileSync(new URL('../build/' + path, import.meta.url));
const { programs, glyphs } = JSON.parse(read('browser/machine.json'));
const { instance: { exports: cpu } } = await WebAssembly.instantiate(read('browser/iskra.wasm'));
cpu._initialize();
for (const { id, contacts } of programs) {
  const frames = JSON.parse(read('compatibility/' + id + '/screens.json'));
  assert.equal(frames.length, contacts.length + 1, id);
  ['', ...contacts].forEach((token, i) => {
    const [code, delay] = token.split('+');
    assert.equal(cpu.advance(code ? parseInt(code, 16) : -1, Number(delay || 0)), 0, id);
    const frame = frames[i];
    assert.deepEqual([cpu.x(), cpu.y()], frame.cursor, id);
    assert.deepEqual([cpu.width(), cpu.height()], [frame.width, frame.height], id);
    for (let y = 0; y < cpu.height(); y++) {
      const row = new Uint8Array(cpu.memory.buffer, cpu.cells()+64*y, cpu.width());
      assert.equal(Array.from(row, b => glyphs[b]).join('').trimEnd(), frame.rows[y], id);
    }
  });
}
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

// Replace the generator's timed stop with an interactive ОСТАН.
const generator = programs.find(p => p.id === 'library-09').contacts;
type([-1, ...generator.slice(0, -1).map(token => parseInt(token, 16))]);
assert.equal(cpu.slice(0x51, 0), 1);
let status = cpu.slice(-4, 0);
while (status === 1) status = cpu.slice(-3, 0);
assert.equal(status, 0);
assert.match(type([]), /OCTAHOB/);
