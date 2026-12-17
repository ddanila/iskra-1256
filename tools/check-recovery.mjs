import { project, wasm } from "./toolchain.mjs";
import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
const read = (name) =>
  readFileSync(new URL("../build/" + name, import.meta.url));
const {
  instance: { exports: c },
} = await WebAssembly.instantiate(read("browser/iskra.wasm"));
c._initialize();
for (const image of ["p7", "trainer"]) {
  const prefix = "semantic/" + image + "/";
  const files = JSON.parse(read(prefix + "project.json"));
  const a = project(
    "main.asm",
    (f) => files[f],
    (s) => wasm(c, s),
    { overlay: true },
  );
  assert.ok(a.bytes, JSON.stringify(a.issues.slice(0, 2)));
  assert.deepEqual(Buffer.from(a.bytes), read(prefix + "rom.bin"));
  for (const [i, x] of Object.entries(a.expected)) {
    assert.equal(a.bytes[i], x);
    a.kind[i] = 1;
  }
  assert.deepEqual(Buffer.from(a.kind), read(prefix + "valid.bin"));
  assert.equal(c.lab_load_mode(2, image === "trainer", 0, 0), 0);
  assert.deepEqual(
    Buffer.from(c.memory.buffer, c.lab_rom(), 16384),
    read(prefix + "rom.bin"),
  );
  console.log(image, "WASM assembly and isolated overlay verified");
}
