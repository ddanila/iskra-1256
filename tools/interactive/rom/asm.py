"""Macros and placement for the resident ROM.

ACC is clear between macros. Every routine fits a 256-byte ROM page, and the
builder adds BANK before a call into the other half.

  set X a b ..   X = a + b + ..       inc X n, dec X n
  page a         select a RAM page    eq|ne|ge|lt X a label
  try r          call r, return if it left an error
  fail n         leave error n        go r      jump to another routine
  say "text"     print                key n     print a word of the language
Operands: a register, [An], a cell, a number, %statement, !operator,
#operand and @class of a contact.
"""

import re

from ... import assembler
from .arithmetic import length, local
from .codes import CLASS, OPERAND, OPERATOR, STATEMENT

# Page zero. The translator's stack is 00..17, the arithmetic uses 30..35, and
# number output and the linker 70..7F.
CELLS = """err tok raw quoted target target2 insert immediate
stepk paused ipo ipb valid seed seed2 nend nsave nrec
kind newkind want fresh slot lv prec items sliced len
block ln ln2 wp last size eo nest from from2 upto upto2 mute
width digits origin made argc argo argp column held
depth opos unary block2 signs begun sign""".split()
RAM = {n: 0x36 + i for i, n in enumerate(CELLS)}
assert max(RAM.values()) < 0x70, max(RAM.values())
PREFIX = {
    "%": STATEMENT,
    "!": OPERATOR,
    "#": OPERAND,
    "@": CLASS,
}


class Pool:
    """Text, gathered into pages with a routine each to print it."""

    def __init__(self):
        self.pages = []
        self.found = {}

    def add(self, text):
        data = text.encode("ascii")
        if text not in self.found:
            if not self.pages or len(self.pages[-1]) + len(data) > 220:
                self.pages.append(bytearray())
            page = self.pages[-1]
            self.found[text] = len(self.pages) - 1, len(page)
            page += data[:-1] + bytes([data[-1] | 128])
        return self.found[text]

    def routines(self):
        for i, page in enumerate(self.pages):
            # A1 walks the page. The high bit marks the last character.
            yield (
                f"text{i}",
                """ADDI lo(chars)
ST A1
loop:
ADD A1
TABLE
ST BD
inc A1
ADD BD
ANDI 127
ST B0
CALL char
ADD BD
ADDI 128
BW2 done
JMP loop
done:
RET
chars:
.byte """
                + ",".join(map(str, page)),
            )


def load(x):
    if x[0] in PREFIX and len(x) > 1:
        x = str(PREFIX[x[0]][x[1:]])
    if x.isdigit():
        n = int(x)
        return "" if n == 0 else f"ADDK {n}" if n < 5 else f"ADDI {n}"
    return "ADD " + x


def macro(body, pool):
    out = []
    for row in body.strip().splitlines():
        row = row.split(" ;")[0].strip()
        if not row or row.startswith(";"):
            continue
        cmd, *a = row.split()
        if cmd == "set":
            out.extend(load(x) for x in a[1:])
            out.append("ST " + a[0])
        elif cmd in ("inc", "dec"):
            n = int(a[1]) if len(a) > 1 else 1
            # The short form stores only to a register or a cell.
            if re.fullmatch(r"\[A[0-7]\]", a[0]):
                out += [f"ADD {a[0]}", ("ADDK" if cmd == "inc" else "SUBK") + f" {n}"]
                out.append("ST " + a[0])
                continue
            while n:
                out.append("ADD " + a[0])
                out.append(f"{'ADDK' if cmd == 'inc' else 'SUBK'}.ST {min(n, 4)}")
                n -= min(n, 4)
        elif cmd == "page":
            out += [load(a[0]), "PAGE"]
        elif cmd in ("eq", "ne", "ge", "lt"):
            x, y, label = a
            if y[0] in PREFIX:
                y = str(PREFIX[y[0]][y[1:]])
            if y.isdigit():
                n = int(y)
                out.append(load(x))
                if cmd in ("eq", "ne"):
                    out.append(f"XORI {n}")
                else:
                    out.append(f"ADDI {256 - n}")
            else:
                if not re.fullmatch("B[0-9A-F]|A[0-7]|\\[A[0-7]\\]", y):
                    out.extend([load(y), "ST BF"])
                    y = "BF"
                out.extend([load(x), "SUB " + y])
                if cmd in ("eq", "ne"):
                    out.append("XORI 0")
            if cmd == "lt":
                skip = f"skip{len(out)}"
                out.extend(["BW2 " + skip, "JMP " + label, skip + ":"])
            else:
                out.append(dict(eq="BW1", ne="BNW1", ge="BW2")[cmd] + " " + label)
        elif cmd == "try":
            ok = f"ok{len(out)}"
            out += ["CALL " + a[0], "ADD err", "XORI 0", "BW1 " + ok, "RET", ok + ":"]
        elif cmd == "fail":
            out += [load(a[0]), "ST err", "RET"]
        elif cmd == "say":
            page, at = pool.add(row[5:-1])
            out += [f"ADDI {at}" if at else "", f"CALL text{page}"]
        elif cmd == "go":
            out += [f"DISPATCH page({a[0]})", f".byte lo({a[0]})"]
        elif cmd == "emit":
            for x in a:
                out += [load(x), "CALL emit"]
        else:
            out.append(row)
    text = "\n".join(x for x in out if x)
    text = re.sub(r"[%!#@](\w+)", lambda m: str(PREFIX[m[0][0]][m[1]]), text)
    return re.sub(
        r"\b(" + "|".join(CELLS) + r")\b(?![(:])",
        lambda m: f"[${RAM[m[0]]:02X}]",
        text,
    )


def place(routines, fixed, hot):
    """Pack routines into ROM pages. A fixed routine names its page.

    The hot ones go first, so they share the lower half and call each other
    without BANK.
    """
    pool = Pool()
    if clash := {name for name, _, _ in routines} & set(CELLS):
        raise ValueError(f"routines named as cells: {clash}")
    for name, body, raw in routines:
        labels = set(re.findall(r"(?m)^(\w+):", body))
        hidden = labels & set(re.findall(r"(?m)^(?:CALL|go|try) (\w+)", body))
        if hidden and not raw:
            raise ValueError(f"{name} calls its own label: {hidden}")
        clash = labels & set(CELLS)
        if clash and not raw:
            raise ValueError(f"{name} has a label named as a cell: {clash}")
    blocks = []
    for name, body, raw in routines:
        blocks.append((name, local(name, body if raw else macro(body, pool))))
    blocks += [(n, local(n, macro(s, pool))) for n, s in pool.routines()]
    cost = {n: length(s) + len(re.findall(r"(?m)^\s*CALL ", s)) for n, s in blocks}
    if len(cost) != len(blocks):
        names = [n for n, _ in blocks]
        raise ValueError("duplicate routines", {n for n in names if names.count(n) > 1})
    for name, n in cost.items():
        if n > 256:
            raise ValueError(f"{name} takes {n} bytes")
    free = [256] * 64
    at = {}
    for name, page in fixed.items():
        at[name] = page * 256
        free[page] -= cost[name]
    if unknown := set(hot) - set(cost):
        raise ValueError(f"no routines {unknown}")
    for name in sorted(cost, key=lambda n: (n not in hot, -cost[n])):
        if name in at:
            continue
        page = next((i for i, n in enumerate(free) if n >= cost[name]), None)
        if page is None:
            raise ValueError(f"ROM full, {sum(cost.values())} bytes, at {name}")
        at[name] = page * 256 + 256 - free[page]
        free[page] -= cost[name]
    out = []
    for name, text in blocks:

        def call(m, name=name):
            target = m[1] if m[1] in at else m[1].rsplit("_", 1)[0]
            far = (at[name] ^ at[target]) & 0x2000
            return ("BANK\n" if far else "") + f"CALL13 {m[1]} & $1FFF"

        text = re.sub(r"(?m)^\s*CALL (\w+)\s*$", call, text)
        out.append(f".org {at[name]}\n{text}\n")
    source = "".join(out)
    data, kind, _, _, names = assembler.assemble(source)
    return source, (bytes(data), bytes(kind), names), cost
