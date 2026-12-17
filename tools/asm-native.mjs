import { spawnSync } from "node:child_process";
import { realpathSync, readFileSync, statSync } from "node:fs";
import { dirname, sep, basename, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { project, formatted, definition, disassemble } from "./toolchain.mjs";

const cli = fileURLToPath(new URL("../build/asm/assembler", import.meta.url));
export function native(source, opts = {}) {
  const flags = ["--ram=" + (opts.kib ?? 4) * 1024];
  if (opts.experimental) flags.push("--experimental");
  if (opts.wrap) flags.push("--wrap");
  const p = spawnSync(cli, flags, {
    input: source,
    encoding: "utf8",
    maxBuffer: 8 << 20,
  });
  if (p.error) throw p.error;
  if (p.status !== 0) {
    const m = /Line (\d+):(\d+): (.*)/.exec(p.stderr);
    if (!m) throw Error(p.stderr || "Assembler failed");
    return { line: +m[1], column: +m[2], error: m[3] };
  }
  const bytes = Array(16384).fill(0),
    kind = bytes.slice(),
    defs = [],
    lines = {},
    origins = {},
    starts = {},
    expected = {};
  for (const record of p.stdout.trim().split("\n")) {
    const [tag, a, b, c, d, e, f] = record.split(" ");
    if (tag === "S") defs.push(definition(a, +b, +c, +d, +e));
    if (tag === "E") expected[a] = +b;
    if (tag === "B") {
      bytes[a] = +b;
      kind[a] = +c;
      lines[a] = +d;
      origins[a] = +e;
      if (+f) starts[a] = +f;
    }
  }
  return { bytes, kind, lines, origins, starts, expected, defs };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const opts = JSON.parse(readFileSync(0, "utf8"));
  if (opts.action === "disassemble") {
    process.stdout.write(
      JSON.stringify(disassemble(opts.bytes, opts.kind, opts.isa, opts)),
    );
  } else {
    const file = realpathSync(opts.file),
      root = dirname(file);
    const read = (name) => {
      const target = realpathSync(resolve(root, name)),
        stat = statSync(target);
      if (
        !target.startsWith(root + sep) ||
        !stat.isFile() ||
        stat.size >= 1048576
      )
        throw Error("Invalid project source");
      return readFileSync(target, "utf8");
    };
    const run = opts.action === "format" ? formatted : project;
    const result = run(
      basename(file),
      read,
      (source) => native(source, opts),
      opts,
    );
    process.stdout.write(JSON.stringify(result));
  }
}
