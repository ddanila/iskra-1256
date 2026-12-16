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
