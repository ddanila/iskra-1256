// Check references to the public explorer against local evidence. No
// published files or running browser are needed to follow a link.
import { readdirSync, readFileSync } from "node:fs";

function* guides() {
  for (const dir of ["firmware", "docs"])
    for (const name of readdirSync(dir).filter((f) => f.endsWith(".md"))) {
      const file = dir + "/" + name;
      yield [file, readFileSync(file, "utf8")];
    }
}

export function recordingLinks(image, paths, files = guides()) {
  const pattern =
    /https:\/\/ddanila\.github\.io\/dac\/iskra-1256\.html\?[^)\s>]+/g;
  const byName = new Map(paths.map((path) => [path.name, path]));
  const links = new Map();
  for (const [file, text] of files)
    for (const [href] of text.matchAll(pattern)) {
      const url = new URL(href);
      const q = url.searchParams;
      const paired = ["compare", "compareBounded", "compareStep", "comparePc"]
        .some((key) => q.has(key));
      if (!paired && !q.has("bounded") && !q.has("recording")) continue;
      const target = q.get("firmware");
      const message = file + " has a stale recording link " + href;
      if (target !== "trainer" && target !== "p7") throw Error(message);
      if (target !== image) continue;
      if (url.hash !== "#machine-code") throw Error(message);
      // Remember both step addresses. Check each against its own path
      // while that recording is in memory, even for a repeated visit.
      function record(full, limit, address, number) {
        const bounded = q.has(limit);
        const name = q.get(bounded ? limit : full);
        const path = byName.get(name);
        const pc = parseInt(q.get(address), 16);
        const step = q.has(number) ? Number(q.get(number)) : null;
        if (
          !path ||
          Boolean(path.prefix) !== bounded ||
          (bounded && q.has(full)) ||
          !/^[0-3][0-9a-f]{3}$/i.test(q.get(address)) ||
          (paired && step === null) ||
          (step !== null && (!Number.isSafeInteger(step) || step < 1))
        )
          throw Error(message);
        if (!links.has(name)) links.set(name, []);
        links.get(name).push({ pc, step, message });
      }
      record("recording", "bounded", "pc", "step");
      if (paired) record("compare", "compareBounded", "comparePc", "compareStep");
    }
  return (index, steps, prefixes) => {
    const { name, prefix } = paths[index];
    for (const { pc, step, message } of links.get(name) || []) {
      // A numbered link names the retiring instruction, even when a
      // different address supplies its operand or table byte.
      if (step !== null) {
        if (steps[step - 1]?.[0] !== pc) throw Error(message);
      } else if (prefix) {
        if (prefix.reader !== pc && !prefixes[pc]?.some(([i]) => i === index))
          throw Error(message);
      } else if (!steps.some((row) => row[0] === pc)) throw Error(message);
    }
  };
}
