// The same macro/include expander used in the assembly editor.
import { readFileSync } from "node:fs";
import { expand } from "./toolchain.mjs";
import { native } from "./asm-native.mjs";
const { roots, files } = JSON.parse(readFileSync(0, "utf8"));
try {
  const rows = roots.flatMap(name => expand(name, file =>
    Object.hasOwn(files, file) ? files[file] : undefined, native).rows);
  process.stdout.write(JSON.stringify({ rows }));
} catch (error) {
  process.stdout.write(JSON.stringify({ error: error.issue ?? {message:error.message} }));
}
