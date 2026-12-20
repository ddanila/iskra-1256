// Some bytes have a well-defined use in a damaged recording even though
// the intact translation never treats them as a record. Keep these out
// of the ordinary grammar's caller graph.
import { hex } from "./reader.mjs";

export function grammarEvidence(data, rom) {
  const uses = {};
  const files = Object.values(data.files).map(text => text.split("\n"));
  const source = slot => {
    const [file, line] = data.loc[slot];
    return files[file][line - 1].split(";")[0].trim();
  };
  const requireAt = (ok, slot) => {
    if (!ok) throw Error("Review payload grammar at " + hex(slot));
  };
  function add(slot, row) {
    const events = (uses[slot] ??= []);
    if (!events.some(r => r.role === row.role && r.path === row.path))
      events.push(row);
  }
  function record(steps, i, path) {
    const row = steps[i];
    const site = row[0], slot = row[7], value = row[8];
    if (site === 0x164c && (row[3] & 255) >= 10) {
      requireAt(row[2] === 3 && rom[slot] === value && row[1] === 0x1600 + value, slot);
      add(slot, {path, step:i+1, site, value, role:"dispatch", target:row[1]});
      return;
    }
    if (row[2] !== 4 || !(slot === 0x1600 || (slot >= 0x163b && slot <= 0x163e)
        || slot === 0x1d80 || slot === 0x1d81 || (slot >= 0x1f65 && slot <= 0x1f6d)
        || slot === 0x1ffe || slot === 0x1fff)) return;
    const at = n => steps[i+n];
    const event = {path, step:i+1, site, value};
    requireAt(rom[slot] === value && (site & 0x3f00) === (slot & 0x3f00) &&
              (at(3)[3] & 255) === value, slot);
    if (at(3)[0] === 0x21b6) {
      const first = uses[slot-1]?.find(e => e.path === path && e.second === i+1);
      requireAt(first && at(3).at(-4) === 0x47 && at(3).at(-1) === value, slot);
      add(slot, {...event, role:"offset", head:slot-1});
      return;
    }
    requireAt(at(3)[0] === 0x238b && at(8)[0] === 0x2392, slot);
    if (at(8)[1] === 0x2394) {
      const advance = value < 32 || value === 0x80 ? 2 : 1;
      const next = steps.slice(i+9, i+52).find(t => t[2] === 4);
      requireAt(next?.[7] === slot + advance, slot);
      add(slot, {...event, role:"skip", next:next[7]});
      return;
    }
    requireAt(at(8)[1] === 0x2359 && at(10)[0] === 0x2564, slot);
    if (value >= 32) {
      requireAt((value & 192) !== 128 && at(16)[1] === 0x2597, slot);
      add(slot, {...event, role:"option"});
      return;
    }
    // All three calls stay on page $1F for the second fetch. Check both
    // writes to the cursor, then read the actual dispatch, even if it
    // selects code without a TABLE. Never infer a ROM address from $11.
    requireAt(at(12)[1] === 0x2587 && at(27)[0] === site && at(27)[7] === slot + 1 &&
              at(108)[0] === 0x258f && at(108).at(-1) === value &&
              at(110)[0] === 0x2593 && at(110).at(-1) === at(27)[8], slot);
    const dispatch = steps.slice(i+111, i+140).find(t => t[0] === 0x164c);
    requireAt(dispatch?.[7] === 0x164e + value, slot);
    const target = value < 10 ? 0x1600 + 256*value + at(27)[8] : undefined;
    if (target !== undefined)
      requireAt(steps.slice(i+111, i+145).find(t => t[2] === 4)?.[7] === target, slot);
    add(slot, {...event, role:"call", second:i+28, low:at(27)[8],
               dispatch:dispatch[7], entry:dispatch[1], target});
  }
  function finish() {
    const roles = [
      [0x1600, "option"], [0x163b, "option"], [0x163c, "skip"], [0x163e, "skip"],
      [0x165c, "dispatch"], [0x165f, "dispatch"],
      [0x1d80, "skip"], [0x1d81, "skip"], [0x1f65, "skip"], [0x1f66, "option"],
      [0x1f67, "skip"], [0x1f68, "call"], [0x1f69, "offset", "skip"], [0x1f6a, "skip"],
      [0x1f6b, "call"], [0x1f6c, "offset", "skip"], [0x1f6d, "skip"],
      [0x1ffe, "call"], [0x1fff, "offset"],
    ];
    for (const [slot, ...required] of roles) {
      requireAt(required.every(role => uses[slot]?.some(e => e.role === role)), slot);
      if (required.includes("call")) {
        const {value, low} = uses[slot].find(e => e.role === "call");
        requireAt(source(slot) === "fault_cursor " + hex(value, 2) + ", " + hex(low, 2)
                  && data.loc[slot].join() === data.loc[slot+1].join(), slot);
      }
    }
    return uses;
  }
  return {record, finish};
}
