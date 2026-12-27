"""Small assembly macros for the resident translator and bytecode runtime.

Each routine is page-local. Reserve space for BANK before placement, then
relax calls within a bank. A0..A7 are the CPU's indirect address registers.
"""

import re
from functools import lru_cache
from .. import assembler
from ..trainer import KEYS
from .engine import local, length, support
from .language import OPS, COMPARE

# One contact per keyword. Reuse 007-30 keys, including its alternate legends.
TOKENS = {
    k: v
    for k, v in KEYS.items()
    if k in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ+-*/=<>#(),[]\n"
    or k
    in (
        "IF",
        "ELSE",
        "END",
        "FOR",
        "UNTIL",
        "WHILE",
        "CALL",
        "AND",
        "OR",
        "NOT",
        "STOP",
        "STEP",
        "CONTINUE",
        "<RUN>",
        "<LIST>",
        "<ERASE>",
        "<TRACE>",
        "<DEBUG>",
        "<LINE>",
        "<RECALL>",
    )
}
TOKENS.update(
    {
        "PRINT": 88,
        "INPUT": 89,
        "PROC": 219,
        "REPEAT": 99,
        "BYTE": 225,
        "PUT": 98,
        "KEY": 95,
        "MOD": 193,
        "XOR": 194,
        "SHL": 222,
        "SHR": 223,
        "QMUL": 224,
        "SLT": 226,
        "NORM": 227,
        "DEC": 220,
        "DPRINT": 221,
        "<=": 145,
        ">=": 154,
        "BCDADD": 216,
        "BCDSUB": 217,
        "<MEM>": 36,
        "<BREAK>": 39,
    }
)
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# page zero 40..7f. 00..17 holds the operator stack while translating.
CELLS = """err line paused valid stepping current ip bank end0 end1 end2 end3
len old size dest index cursor token lo hi tmp tmp2 opage offset immediate
nest block startp starto patchp patcho var limit stack prec lhs oper rhs
temp result array cond beginp begino arg target saved debug calls routine
fromline toline count first last scratch work state low high aux mark""".split()
RAM = {n: 64 + i for i, n in enumerate(CELLS)}
assert max(RAM.values()) < 128
OP = [
    "halt",
    "dec",
    "dprint",
    "line",
    "next",
    "lit",
    "mov",
    "byte",
    "jump",
    "zero",
    "up",
    "print",
    "input",
    "key",
    "put",
    "read",
    "write",
    "call",
    "ret",
    "bcdadd",
    "bcdsub",
    "qmul",
    "slt",
    "norm",
    *OPS.values(),
    *("if_" + c for c in COMPARE),
]


def opcode(name):
    return OP.index(name)


def load(x):
    if x.startswith("%"):
        x = str(opcode(x[1:]))
    if x.startswith("@"):
        x = str(TOKENS[x[1:]])
    if x.isdigit():
        return f"ADDI {x}"
    return "ADD " + x


def macro(body):
    out = []
    for row in body.strip().splitlines():
        row = row.strip()
        if not row or row.startswith(";"):
            continue
        cmd, *a = row.split()
        if cmd == "set":
            out.extend(load(x) for x in a[1:])
            out.append("ST " + a[0])
        elif cmd in ("inc", "dec"):
            out.extend(
                [
                    "ADD " + a[0],
                    ("ADDK.ST " if cmd == "inc" else "SUBK.ST ")
                    + (a[1] if len(a) > 1 else "1"),
                ]
            )
        elif cmd == "page":
            if a[0] != "0":
                out.append(load(a[0]))
            out.append("PAGE")
        elif cmd in ("eq", "ne", "ge", "lt"):
            x, y, label = a
            if y.startswith("@"):
                y = str(TOKENS[y[1:]])
            if y.startswith("%"):
                y = str(opcode(y[1:]))
            if y.isdigit():
                out.extend(
                    [
                        load(x),
                        (
                            "XORI " + y
                            if cmd in ("eq", "ne")
                            else "ADDI " + str(256 - int(y))
                        ),
                    ]
                )
            else:
                out.extend([load(y), "ST BF", load(x), "SUB BF"])
                if cmd in ("eq", "ne"):
                    out.append("XORI 0")
            if cmd == "lt":
                skip = f"skip{len(out)}"
                out.extend(["BW2 " + skip, "JMP " + label, skip + ":"])
            else:
                out.append(dict(eq="BW1", ne="BNW1", ge="BW2")[cmd] + " " + label)
        elif cmd == "try":
            ok = "ok" + str(len(out))
            out.extend(
                ["CALL " + a[0], "ADD err", "XORI 0", "BW1 " + ok, "RET", ok + ":"]
            )
        elif cmd == "fail":
            out.extend([load(a[0]), "ST err", "RET"])
        elif cmd == "emit":
            for i, x in enumerate(a):
                out.extend([load(x), "CALL " + ("beginop" if not i else "emit")])
        elif cmd == "say":
            for c in row[4:].replace("_", " "):
                out.extend([load(str(ord(c))), "CALL print"])
        elif cmd == "go":
            out.extend([f"DISPATCH page({a[0]})", f".byte lo({a[0]})"])
        else:
            out.append(row)
    return re.sub(
        r"\b(" + "|".join(CELLS) + r")\b(?![(])",
        lambda m: f"[${RAM[m[0]]:02X}]",
        "\n".join(out),
    )


def assemble(parts, fixed):
    libs = {key for key, _ in libraries()}
    blocks = []
    for n, body in parts:
        s = local(n, body if n in libs else macro(body))
        cost = length(s) + s.count("CALL ")
        if cost > 256:
            raise ValueError((n, cost))
        blocks.append((cost, n, s))
    pages = [0] * 64
    addresses = {}
    result = []
    for n, pg in fixed.items():
        addresses[n] = pg * 256
        pages[pg] = 256
    for cost, n, s in sorted(blocks, reverse=True):
        if n not in fixed:
            pg = next((i for i, v in enumerate(pages) if v + cost <= 256), None)
            if pg is None:
                raise ValueError(("ROM full", sum(v[0] for v in blocks), n))
            addresses[n] = pg * 256 + pages[pg]
            pages[pg] += cost
        result.append((n, s))
    out = []
    for n, s in result:

        def resolve(m, n=n):
            name = m[1]
            return (
                "BANK\n" if (addresses[n] ^ addresses[name]) & 8192 else ""
            ) + f"CALL13 {name} & $1FFF"

        s = re.sub(r"(?m)^\s*CALL (\w+)\s*$", resolve, s)
        out.append(f".org {addresses[n]}\n" + s + "\n")
    src = "".join(out)
    data, kind, _, _, names = assembler.assemble(src)
    return src, (bytes(data), bytes(kind), names)


def libraries():
    for n, s in support():
        if n == "fn_mul":
            # The word result discards the upper half of the full product.
            s = """ST B4
ST B5
ADD B3
XORI 0
BW1 small
ADD B3
ST B6
CALL mulhalf
small:
ADD B2
ST B6
CALL mulhalf
ADD B4
ST B0
ADD B5
ST B1
RET"""
        if n in ("fn_div", "fn_mod"):
            s = s.replace("CALL fault", "RET")
        yield n, s
    yield (
        "mulhalf",
        "".join(
            f"""CALL mulshift
ADD B6
ANDI {1 << bit}
BW1 skip{bit}
CALL mulsum
skip{bit}:
"""
            for bit in reversed(range(8))
        )
        + "RET",
    )
    yield (
        "mulshift",
        """ADD B5
ADD B5
ST B5
ADD B4
ADD B4
ST B4
BW2 carry
RET
carry:
ADD B5
ADDK.ST 1
RET""",
    )
    yield (
        "mulsum",
        """ADD B4
ADD B0
ST B4
BW2 carry
JMP high
carry:
ADD B5
ADDK.ST 1
high:
ADD B5
ADD B1
ST B5
RET""",
    )


def routines():
    from .resident import editor, compiler, expressions, flow
    from .vm import runtime

    return [*libraries(), *editor(), *compiler(), *expressions(), *flow(), *runtime()]


@lru_cache(None)
def build():
    return assemble(routines(), dict(entry=0, reset=1, gates=2))
