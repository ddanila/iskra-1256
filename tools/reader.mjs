// Lower the reviewed boundaries to small operations. Both the reference
// interpreter and the readable listing consume these same operations.
export const hex = (x, width = 4) =>
  "$" + x.toString(16).toUpperCase().padStart(width, "0");
export const next = (pc, n) => (pc & 0x3f00) | ((pc + n) & 255);

// Keep the event index stable even when a recording shares identical rows.
export function expandRows(path) {
  const { rowPool, steps } = path;
  if (rowPool) {
    for (let i = 0; i < steps.length; ++i) {
      const id = steps[i];
      if (!Number.isInteger(id) || !Array.isArray(rowPool[id]))
        throw Error("Invalid retirement row at step " + (i + 1));
      steps[i] = rowPool[id];
    }
    delete path.rowPool;
  }
  return path;
}
export const cell = (a) =>
  a < 24 || a > 47
    ? hex(a)
    : a < 32
      ? "A" + (a - 24)
      : "B" + (a - 32).toString(16).toUpperCase();

export function decode(pc, rom, width) {
  const b = rom[pc],
    k = rom[next(pc, 1)];
  const d = { pc, fall: next(pc, width) };
  if (b < 32) return { ...d, op: "call", addr: b * 256 + k };
  if (b >= 44 && b <= 47)
    return {
      ...d,
      op: ["!W1", "W1", "W2", "jump"][b - 44],
      addr: (pc & 0x3f00) | k,
    };
  if (b < 36)
    return { ...d, op: ["xor", "and", "or", "add"][b - 32], value: k };
  if (b === 36 || b === 37)
    return { ...d, op: b === 36 ? "add" : "store", addr: k, mask: 255 };
  if (b < 64) {
    const op = {
      38: "table",
      39: "exchange",
      40: "poll",
      41: "io",
      48: "dispatch",
      49: "bank",
      53: "decimal+",
      54: "decimal-",
      59: "return",
      63: "page",
    }[b];
    if (!op) throw Error("No reviewed interpretation for " + hex(pc));
    return { ...d, op, value: k };
  }
  if ((b & 0xf8) === 88 || (b & 0xf8) === 104)
    return {
      ...d,
      op: b & 4 ? "add" : "sub",
      value: 1 + (b & 3),
      writeBack: b < 96,
    };
  const group = b >> 4;
  const wide = [4, 8, 12].includes(group);
  return {
    ...d,
    op: b < 128 ? "sub" : b < 192 ? "add" : "store",
    addr: wide ? 32 + (b & 15) : 24 + (b & 7),
    indirect: !wide && !!(b & 8),
    mask: wide || group % 4 === 3 ? 255 : group & 1 ? 15 : 240,
  };
}

export function describe(d, operand) {
  const { pc, op, addr, indirect, value, mask, fall, writeBack } = d;
  const base = addr === undefined ? "" : cell(addr);
  const target = indirect
    ? "RAM[PAGE:" + base + "]"
    : base.startsWith("$")
      ? "RAM[" + base + "]"
      : base;
  const part = mask === 15 ? ".low" : mask === 240 ? ".high" : "";
  const x = value === undefined ? target + part : hex(value, 2);
  const alias = operand?.replace(/[\[\]]/g, "");
  const note =
    alias &&
    /^[a-z_]+\w*$/i.test(alias) &&
    alias.toUpperCase() !== base &&
    (mask || ["xor", "and", "or", "add", "sub"].includes(op))
      ? alias + " = " + (mask ? base : x)
      : "";
  const result = { note };
  let line;
  if (op === "add" || op === "sub") {
    const plus = op === "add";
    const flag = (a, b, n) =>
      plus ? a + " + " + b + " ≥ " + n : a + " ≥ " + b;
    result.tests = [
      flag("low(ACC)", "low(" + x + ")", 16),
      flag("ACC", x, 256),
    ];
    line =
      (writeBack ? "RAM[0:last.low]" : "ACC") +
      " ← byte(ACC " +
      (plus ? "+ " : "− ") +
      x +
      ")" +
      (writeBack ? "   ACC ← 0" : "");
  } else if (["and", "or", "xor"].includes(op)) {
    const expr = "ACC " + op.toUpperCase() + " " + x;
    result.tests = [
      expr + " = 0",
      op === "or"
        ? "false"
        : "ACC + " + (op === "and" ? "(ACC AND NOT " + x + ")" : x) + " ≥ 256",
    ];
    line = "ACC ← " + expr;
  } else if (op.startsWith("decimal")) {
    const plus = op === "decimal+";
    result.tests = plus
      ? ["last low digit carried", "last high digit carried"]
      : [
          "last low digit had no borrow",
          "last high digit had no borrow (group $10 uses W1)",
        ];
    line =
      "digits[0:8−skip] " +
      (plus ? "+=" : "−=") +
      " digits[base+skip:base+8] + round   ACC ← 0";
    result.note =
      "Packed decimal, low digit first. skip = ACC & 7, base = bit 3 ? $08 : $10, round = bit 7.";
  } else if (op.endsWith("W1") || op === "W2") {
    line = "ACC ← 0   if " + op + " go to " + hex(addr) + " else " + hex(fall);
  } else {
    switch (op) {
      case "store":
        line =
          target + part + " ← " + (part ? "low(ACC)" : "ACC") + "   ACC ← 0";
        break;
      case "call":
        line = "push " + hex(fall) + "   call BANK | " + hex(addr);
        break;
      case "return":
        line = "PC ← pop()   BANK ← bank(PC)";
        break;
      case "jump":
        line = "go to " + hex(addr);
        break;
      case "page":
        line = "PAGE ← ACC   ACC ← 0";
        break;
      case "bank":
        line = "BANK ← " + hex((pc & 8192) ^ 8192);
        break;
      case "table":
        line = "ACC ← ROM[" + hex(pc >> 8, 2) + ":ACC]";
        break;
      case "dispatch":
        line =
          "slot ← " +
          hex(pc >> 8, 2) +
          ":byte(" +
          hex(fall & 255, 2) +
          " + ACC)\nPC ← " +
          hex(value, 2) +
          ":ROM[slot]   BANK ← bank(PC)   ACC ← 0";
        break;
      case "exchange":
        line = "OUT ← ACC   ACC ← IN   IN ← 0";
        break;
      case "poll":
        line = "poll devices   ACC ← 0";
        result.tests = ["true", "request pending"];
        break;
      case "io":
        line = "if ACC = 0 select OUT   ACC ← device status";
        result.tests = ["device answered", "false"];
        break;
      default:
        throw Error("Missing operation " + op);
    }
  }
  result.line = line;
  return result;
}

// Independent execution of the reader operations. Replay supplies external
// device replies and installed-memory presence, never arithmetic results.
export function replay(steps, code, rom, visit = () => {}, keys = [], capacity) {
  const ram = new Uint8Array(65536),
    stack = Array(16).fill(-1);
  let sp = 0,
    pc = 0,
    a = 0,
    w1 = false,
    w2 = false,
    bank = 0,
    page = 0;
  let input = 0,
    output = 0,
    device = 0,
    last = 0,
    producer = 16384;
  const packed = () => a | (w1 << 8) | (w2 << 9) | (bank << 10) | (page << 11);
  const resets = new Set();
  for (const [i, contact] of keys) {
    if (contact !== "reset") continue;
    if (!Number.isInteger(i) || i < 5 || i >= steps.length || resets.has(i))
      throw Error("Invalid S108 boundary");
    resets.add(i);
  }
  for (let i = 0; i < steps.length; ++i) {
    if (resets.has(i)) {
      // The host drives S108 only in the trainer idle loop. Leave the
      // previous instruction's real successor intact. No branch to $0100.
      const idle = [0x0f10, 0x0f11, 0x0f13, 0x0f15, 0x0f16];
      if (pc !== idle[0] || idle.some((p, n) => steps[i - 5 + n][0] !== p))
        throw Error("S108 outside idle poll");
      pc = 0x0100;
      sp = bank = a = input = output = device = 0;
      w1 = w2 = false;
      producer = 16384;
      stack.fill(-1);
      last = 0xff;
      // P2 PAGE and the RAM array survive.
    }
    const row = steps[i],
      d = code[pc];
    function fail(why) {
      throw Error(
        "Step " + (i + 1) + " at " + hex(pc) + " · " + why + " · " + row,
      );
    }
    if (!d || pc !== row[0] || packed() !== row[3] || sp !== row[5])
      fail("entry state");
    const { op, addr, mask, value, writeBack, indirect } = d;
    let dest = d.fall,
      pos = 7,
      event = 0;
    function access(address, bits, store) {
      const write = store !== undefined,
        present = row[pos] < 2;
      if (capacity !== undefined && present !== (address < capacity))
        fail("installed memory at " + hex(address));
      const old = present ? ram[address] : 0;
      const val = write
        ? (old & ~bits) | ((store << (bits === 240 ? 4 : 0)) & bits)
        : old;
      if (
        (row[pos] & 1) !== +write ||
        row[pos + 1] !== address ||
        row[pos + 2] !== bits ||
        row[pos + 3] !== old ||
        row[pos + 4] !== val
      )
        fail("RAM " + hex(address));
      pos += 5;
      if (present && write) ram[address] = val;
      return (val & bits) >> (bits === 240 ? 4 : 0);
    }
    visit(i, ram, d, producer);
    if (mask) last = indirect ? page * 256 + access(addr, 255) : addr;
    if (op === "store") {
      access(last, mask, a);
      a = 0;
    } else if (op === "add" || op === "sub") {
      const b = value ?? access(last, mask),
        plus = op === "add";
      w1 = plus ? (a & 15) + (b & 15) >= 16 : (a & 15) >= (b & 15);
      w2 = plus ? a + b >= 256 : a >= b;
      a = (a + (plus ? b : -b)) & 255;
      if (writeBack) {
        last &= 255;
        access(last, 255, a);
        a = 0;
      }
      producer = pc;
    } else if (op === "xor" || op === "and" || op === "or") {
      w2 =
        op === "xor"
          ? a + value >= 256
          : op === "and" && a + (a & ~value) >= 256;
      a = op === "xor" ? a ^ value : op === "and" ? a & value : a | value;
      w1 = a === 0;
      producer = pc;
    } else if (op.startsWith("decimal")) {
      const skip = a & 7,
        base = a & 8 ? 8 : 16,
        sign = op === "decimal+" ? 1 : -1;
      let carry = (a >> 7) * sign;
      for (let j = 0; j < 8 - skip; j++) {
        const src = access(base + skip + j, 255),
          dst = access(j, 255);
        let pair = 0;
        for (const shift of [0, 4]) {
          const digit =
            ((dst >> shift) & 15) + sign * ((src >> shift) & 15) + carry;
          carry = Math.floor(digit / 10);
          pair |= (digit - 10 * carry) << shift;
          if (!shift) w1 = sign > 0 ? carry > 0 : carry >= 0;
        }
        w2 = sign > 0 ? carry > 0 : base === 16 ? w1 : carry >= 0;
        access(j, 255, pair);
      }
      a = 0;
      producer = pc;
    } else if (op === "call") {
      event = 1;
      sp = (sp + 1) & 15;
      stack[sp] = dest;
      dest = bank * 8192 + addr;
    } else if (op === "return") {
      event = 2;
      dest = stack[sp];
      stack[sp] = -1;
      sp = (sp - 1) & 15;
      bank = dest >> 13;
    } else if (op === "jump") dest = addr;
    else if (op === "W1" || op === "!W1" || op === "W2") {
      if (op === "W2" ? w2 : op === "W1" ? w1 : !w1) dest = addr;
      a = 0;
    } else if (op === "dispatch" || op === "table") {
      const dispatch = op === "dispatch",
        slot = next(pc, a + (dispatch ? 2 : -(pc & 255)));
      event = dispatch ? 3 : 4;
      if (row[7] !== slot || row[8] !== rom[slot]) fail("table slot");
      pos += 2;
      if (dispatch) {
        dest = 256 * value + rom[slot];
        bank = dest >> 13;
        a = 0;
      } else a = rom[slot];
    } else if (op === "page") {
      page = a;
      a = 0;
    } else if (op === "bank") bank = (pc >> 13) ^ 1;
    else {
      pos += 3;
      if (op === "exchange") {
        event = 7;
        output = a;
        a = input;
        input = 0;
      } else {
        producer = pc;
        if (op === "io") {
          event = 5;
          if (!a) device = output;
          input = row[8];
          a = row[4] & 255;
          w1 = !!(row[4] & 256);
          w2 = false;
        } else if (op === "poll") {
          event = 6;
          a = 0;
          w1 = true;
          w2 = !!(row[4] & 512);
        } else fail("unsupported operation");
      }
      if (device !== row[7]) fail("selected device");
      if (input !== row[8] || output !== row[9]) fail("I/O latches");
    }
    if (
      event !== row[2] ||
      dest !== row[1] ||
      packed() !== row[4] ||
      sp !== row[6] ||
      pos !== row.length
    )
      fail("exit state");
    pc = dest;
  }
}

// A straight-line contract ends at the first transfer. Keep indirect and
// decimal references symbolic. They can alias direct cells at run time.
export function segment(code, pc) {
  const inputs = new Set(),
    writes = new Set(),
    path = [];
  function read(...keys) {
    for (const key of keys) {
      const base = key.split(".")[0];
      if (!writes.has(key) && !writes.has(base)) inputs.add(key);
    }
  }
  function write(...keys) {
    for (const key of keys) writes.add(key);
  }
  let last;
  while (code[pc] && !path.includes(pc)) {
    const { op, mask, addr, indirect, writeBack, fall } = code[pc];
    path.push(pc);
    if (mask) {
      const base = cell(addr);
      if (indirect) read("PAGE", base);
      last = indirect ? "saved " + base : base;
      const target = indirect ? "RAM[PAGE:" + base + "]" : base;
      const field =
        target + (mask === 15 ? ".low" : mask === 240 ? ".high" : "");
      if (op === "store") {
        read("ACC");
        write(field, "ACC");
      } else read(field);
      write("last");
    }
    if (["add", "sub", "xor", "or", "and"].includes(op)) {
      read("ACC");
      write("ACC", "W1", "W2");
      if (writeBack) {
        if (!last) read("last.low");
        write(
          !last || last.startsWith("saved ")
            ? "RAM[0:" + (last || "last.low") + "]"
            : last,
          "last",
        );
      }
    } else if (op.startsWith("decimal")) {
      read("ACC", "aligned digits", "destination digits");
      write("destination digits", "ACC", "W1", "W2");
    } else if (op === "io") {
      read("ACC", "OUT", "device");
      write("ACC", "IN", "W1", "W2", "device");
    } else if (op === "poll") {
      read("device");
      write("ACC", "W1", "W2");
    } else if (op === "exchange") {
      read("ACC", "IN");
      write("OUT", "IN", "ACC");
    } else if (op === "bank") write("BANK");
    else if (op === "page") {
      read("ACC");
      write("PAGE", "ACC");
    } else if (op === "table") {
      read("ACC", "ROM");
      write("ACC");
    } else if (op === "call") {
      read("BANK", "SP");
      write("SP", "stack");
      break;
    } else if (op === "return") {
      read("SP", "stack");
      write("SP", "BANK");
      break;
    } else if (op === "dispatch") {
      read("ACC", "ROM");
      write("ACC", "BANK");
      break;
    } else if (op === "jump") break;
    else if (["W1", "!W1", "W2"].includes(op)) {
      read(op.replace("!", ""));
      write("ACC");
      break;
    }
    pc = fall;
  }
  return { inputs: [...inputs], writes: [...writes], path };
}
