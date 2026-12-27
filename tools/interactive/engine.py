"""Generate one fixed ROM per architecture. No program-specific handlers."""

from functools import lru_cache
from pathlib import Path
from .. import assembler
from ..fast.layout import size
from .bytecode import layout, ARITH, COMPARE, BRANCH, WIDE

INC = "ADD A0\nADDK.ST 1\n"
STEP = "ADD A4\nADDK.ST 1\n"
BACK = "ADD A4\nSUBK.ST 1\n"
NEXT = INC + "ADD [A0]\n"
JUMP = NEXT + "ST A0\n"
# Branch operands store the address immediately before the destination.
# Decrement in the handler so the file itself uses ordinary byte offsets.
JUMP += "ADD A0\nSUBK.ST 1\n"


def get(*cells):
    return "".join(NEXT + f"ST {x}\n" for x in cells)


def compare(op, x, y, yes, no):
    if op in ("gt", "le"):
        x, y = y, x
        op = {"gt": "lt", "le": "ge"}[op]
    code = f"ADD {x}\nSUB {y}\n"
    if op in ("eq", "ne"):
        code += "XORI 0\n"
    if op in ("lt", "ne"):
        yes, no = no, yes
    return (
        code + ("BW1 " if op in ("eq", "ne") else "BW2 ") + yes + "\nJMP " + no + "\n"
    )


def wide_load(i, b):
    return f"ADD [A{i}]\nST B{b}\nADD A{i}\nADDK.ST 1\nADD [A{i}]\nST B{b + 1}\n"


def binary(op):
    if op in ("add", "sub"):
        f = op.upper()
        k = "ADDK" if op == "add" else "SUBK"
        c = "carry" if op == "add" else "plain"
        return (
            f"""ADD B0
{f} B2
ST B0
BW2 {c}
"""
            + ("JMP plain\n" if op == "add" else "")
            + f"""carry:
ADD B1
{k} 1
ST B1
plain:
ADD B1
{f} B3
ST B1
RET"""
        )
    if op in COMPARE or op == "slt":
        sign = (
            "ADD B1\nXORI 128\nST B1\nADD B3\nXORI 128\nST B3\n" if op == "slt" else ""
        )
        op = "lt" if op == "slt" else op
        return (
            sign
            + "ADD B1\nSUB B3\nXORI 0\nBW1 low\n"
            + compare(op, "B1", "B3", "yes", "no")
            + "low:\n"
            + compare(op, "B0", "B2", "yes", "no")
            + "yes:\nADDK 1\nno:\nST B0\nST B1\nRET"
        )
    if op == "mul":
        return "CALL product\nADD B4\nST B0\nADD B5\nST B1\nRET"
    if op in ("div", "mod"):
        return (
            """ADD B2
XORI 0
BNW1 divide
ADD B3
XORI 0
BNW1 divide
CALL fault
divide:
ST B4
ST B5
again:
ADD B1
SUB B3
XORI 0
BW1 low
ADD B1
SUB B3
BW2 take
JMP finish
low:
ADD B0
SUB B2
BW2 take
JMP finish
take:
CALL fn_sub
ADD B4
ADDK.ST 1
BW2 high
JMP again
high:
ADD B5
ADDK.ST 1
JMP again
finish:
"""
            + ("ADD B4\nST B0\nADD B5\nST B1\n" if op == "div" else "")
            + "RET"
        )
    if op in ("shl", "shr"):
        return (
            """ADD B3
XORI 0
BNW1 clear
ADD B2
ADDI 240
BW2 clear
loop:
ADD B2
XORI 0
BW1 finish
ADD B2
SUBK.ST 1
"""
            + (
                "CALL doubleword\n"
                if op == "shl"
                else """ADDI 15
ST B4
rotate:
CALL doubleword
ADD B5
ADD B0
ST B0
ADD B4
SUBK.ST 1
ADD B4
XORI 0
BNW1 rotate
ADD B1
ANDI 127
ST B1
"""
            )
            + """JMP loop
clear:
ST B0
ST B1
finish:
RET"""
        )
    if op in ("band", "bor", "bxor"):
        test = {
            "band": "SUBK 2\nBW2 one",
            "bor": "XORI 0\nBNW1 one",
            "bxor": "XORI 1\nBW1 one",
        }[op]
        return f"""ST B6
ST B7
ADDI 16
ST B8
loop:
CALL doubleword
ADD B5
ST B9
ADD B3
ADD B3
ST B3
BW2 bit
JMP lo
bit:
ADD B9
ADDK.ST 1
lo:
ADD B2
ADD B2
ST B2
BW2 inc
JMP merge
inc:
ADD B3
ADDK.ST 1
merge:
ADD B7
ADD B7
ST B7
ADD B6
ADD B6
ST B6
BW2 plus
JMP upper
plus:
ADD B7
ADDK.ST 1
upper:
ADD B9
{test}
JMP advance
one:
ADD B6
ADDK.ST 1
advance:
ADD B8
SUBK.ST 1
ADD B8
XORI 0
BNW1 loop
ADD B6
ST B0
ADD B7
ST B1
RET"""
    raise ValueError(op)


def handler(op, stack):
    if op == "jump":
        return JUMP
    if op == "zero":
        return (
            get("A1") + "ADD [A1]\nXORI 0\nBW1 take\n" + INC + "JMP end\ntake:\n" + JUMP
        )
    if op in BRANCH:
        return (
            get("A1", "A2")
            + compare(op[:-1], "[A1]", "[A2]", "take", "skip")
            + "skip:\n"
            + INC
            + "JMP end\ntake:\n"
            + JUMP
        )
    if op == "call":
        return get("A1") + "ADD A0\nADDK 1\nST [A1]\n" + JUMP
    if op == "ret":
        return get("A1") + "ADD [A1]\nST A0\n"
    if op == "input":
        return get("A1") + "CALL key\nADD B0\nST [A1]\n"
    if op == "output":
        return get("A1") + "ADD [A1]\nST B0\nCALL put\n"
    if op == "mov":
        return get("A1", "A2") + "ADD [A2]\nST [A1]\n"
    if op == "push":
        return get("A1") + "ADD BF\nST [A4]\n" + STEP + "ADD [A1]\nST BF\n"
    if op == "pop":
        return get("A1") + "ADD BF\nST [A1]\n" + BACK + "ADD [A4]\nST BF\n"
    if op in ("read", "sumat", "write", "copyat"):
        head = get("A1", "A2", "A3")
        if op == "write":
            return (
                head
                + "ADD [A2]\nST A5\nADD [A3]\nST B0\nADD A1\nPAGE\nADD B0\nST [A5]\nADDK 1\nPAGE\n"
            )
        head += "ADD [A3]\nST A5\nADD A2\nPAGE\nADD [A5]\nST B0\n"
        if op == "copyat":
            return head + "ADD A1\nPAGE\nADD B0\nST [A5]\nADDK 1\nPAGE\n"
        return (
            head
            + "ADDK 1\nPAGE\nADD B0\n"
            + ("ADD [A1]\n" if op == "sumat" else "")
            + "ST [A1]\n"
        )
    if op in ("plus", "minus"):
        return (
            get("A1", "A2")
            + "ADD [A1]\n"
            + ("ADD" if op == "plus" else "SUB")
            + " [A2]\nST [A1]\n"
        )
    if op in ("up", "down"):
        return (
            get("A1", "A2")
            + "ADD [A1]\nSUB [A2]\nXORI 0\nBW1 skip\nADD [A1]\n"
            + ("ADDK" if op == "up" else "SUBK")
            + " 1\nST [A1]\n"
            + JUMP
            + "JMP end\nskip:\n"
            + INC
        )
    if op in ("bcdadd", "bcdsub"):
        text = get("A1", "A2", "A3")
        for pointer, base in (("A2", 0), ("A3", 8)):
            for i in range(8):
                text += (
                    f"ADD [{pointer}]\nST [${base + i:02X}]\nADD {pointer}\nADDK.ST 1\n"
                )
        text += "ADDI 8\n" + op.upper() + "\n"
        for i in range(8):
            text += f"ADD [${i:02X}]\nST [A1]\nADD A1\nADDK.ST 1\n"
        return text
    if op == "movw":
        return get("A1", "A2") + wide_load(2, 0) + "CALL storeword\n"
    if op in WIDE:
        return (
            get("A1", "A2", "A3")
            + wide_load(2, 0)
            + wide_load(3, 2)
            + "CALL fn_"
            + op.removesuffix("w")
            + "\nCALL storeword\n"
        )
    # Fused multiply-accumulate always takes explicit slots.
    stack = stack and op != "mac"
    head = BACK if stack else get("A1", "A2", "A3")
    x, y, d = ("[A4]", "BF", "BF") if stack else ("[A2]", "[A3]", "[A1]")
    if op in ("add", "sub"):
        return head + f"ADD {x}\n{op.upper()} {y}\nST {d}\n"
    if op in COMPARE:
        return (
            head + compare(op, x, y, "yes", "no") + "yes:\nADDK 1\nno:\nST " + d + "\n"
        )
    return (
        head
        + f"ADD {x}\nST B0\nADD {y}\nST B2\nST B1\nST B3\nCALL {'mulbyte' if op in ('mul', 'mac') else 'fn_' + op}\nADD B0\n"
        + ("ADD [A1]\n" if op == "mac" else "")
        + f"ST {d}\n"
    )


def support():
    yield "storeword", "ADD B0\nST [A1]\nADD A1\nADDK.ST 1\nADD B1\nST [A1]\nRET"
    yield (
        "doubleword",
        """ST B5
ADD B1
ADD B1
ST B1
BW2 bit
JMP low
bit:
ADDK 1
ST B5
low:
ADD B0
ADD B0
ST B0
BW2 carry
RET
carry:
ADD B1
ADDK.ST 1
RET""",
    )
    for op in (*ARITH, "slt"):
        yield "fn_" + op, binary(op)
    root = Path("examples/fast")
    multiply = (root / "multiply.asm").read_text().split("done:")[0]
    yield "mulbyte", "ADD B2\nST B1\n" + multiply + "ADD B2\nST B0\nRET"
    for name, file, start in [
        ("key", "keyboard", "read_key"),
        ("arm", "keyboard", "arm"),
        ("put", "display", "put"),
    ]:
        text = (
            (root / "lib" / (file + ".asm"))
            .read_text()
            .split(".proc " + start + "\n")[1]
            .split(".endproc")[0]
        )
        yield (
            name,
            "\n".join(
                l.replace(".wait", "wait")
                for l in text.splitlines()
                if not l.startswith(".") or l.startswith(".wait")
            ),
        )
    product = (root / "numeric/product.asm").read_text().split("product:")[1]
    yield "product", product.replace("ADDI 20", "ADDI 16")
    # Shared numeric primitives. Keep the loop, iteration counter, coordinates
    # and pixel stores in bytecode, never in the ROM handlers.
    src = (root / "numeric/mandelbrot.asm").read_text()
    radius = src.split("radius:")[1].split(".org")[0]
    yield "align", src.split("align:")[1].split("update:")[0]
    setup = "ADD B0\nST BB\nADD B1\nST BC\nADD B2\nST BD\nADD B3\nST BE\n"
    yield "radius", radius
    yield "fn_norm", setup + "CALL radius\nADD BF\nST B0\nST B1\nRET"
    yield (
        "fn_qmul",
        setup
        + radius.split("check:")[0]
        + """check:
ADD BB
ST B0
ADD BC
ST B1
ADD BD
ST B2
ADD BE
ST B3
CALL product
CALL align
ADD B9
XORI 0
BNW1 negate
ADD B6
ST B0
ADD B7
ST B1
RET
negate:
SUB B6
ST B0
BW2 high
SUB B7
SUBK 1
ST B1
RET
high:
SUB B7
ST B1
RET""",
    )


def local(name, text):
    import re

    labels = re.findall(r"(?m)^\s*(\w+):", text)
    for label in labels:
        text = re.sub(r"\b" + label + r"\b", name + "_" + label, text)
    return name + ":\n" + text.strip() + "\n"


def length(text):
    total = 0
    for line in text.splitlines():
        s = line.split(";")[0].strip().split(":")[-1].strip()
        if s:
            total += (
                len(s.split(","))
                if s.startswith(".byte")
                else 2
                if s.startswith(("DISPATCH", "CALL13"))
                else size(s)
            )
    return total


def pack(parts, base):
    pages = []
    out = []
    for part in sorted(parts, key=length, reverse=True):
        n = length(part)
        if n > 256:
            raise ValueError(part[:60])
        i = next((i for i, used in enumerate(pages) if used + n <= 256), len(pages))
        if i == len(pages):
            pages.append(0)
        pc = base + i * 256 + pages[i]
        out.append(f".org {pc}\n" + part)
        pages[i] += n
    return "\n".join(out)


@lru_cache(None)
def source(engine, editor=False):
    spec = layout(engine)
    stack = engine.startswith("stack")
    threaded = engine in ("threaded", "hybrid")
    table = ".byte " + ",".join("lo(s_" + o + ")" for o in spec)
    loop = NEXT + "DISPATCH page(gates)\n" + table + "\n"
    text = (
        """entry:
CALL run
done:
JMP done
fault:
JMP fault
run:
ANDI 0
ADDI 255
ST A0
ADDI 224
ST A4
ST BF
ADDK 1
PAGE
loop:
"""
        + loop
        + """.org 256
reset:
ANDI 0
DISPATCH page(entry)
.byte lo(entry)
.org 512
gates:
again:
DISPATCH page(loop)
.byte lo(loop)
"""
    )
    parts = []
    for op in spec:
        text += "s_" + op + ":\n"
        if op == "halt":
            text += "RET\n"
            continue
        name = "h_" + op
        if threaded:
            text += f"DISPATCH page({name})\n.byte lo({name})\n"
        else:
            text += f"CALL {name}\nJMP again\n"
        body = handler(op, stack) + "end:\n"
        if editor and op == "up":
            # The editor runs threaded code, so RET goes back to the prompt.
            body = "POLL\nBW2 stop\n" + body + "JMP fetch\nstop:\nST [$40]\nRET\n"
        if threaded:
            body += "fetch:\n" + loop
        else:
            body += "RET\n"
        parts.append(local(name, body))
    parts.extend(local(n, t) for n, t in support())
    return text + pack(parts, 768)


@lru_cache(None)
def rom(engine):
    data, kind, _, _, names = assembler.assemble(source(engine))
    if any(kind[8192:]):
        raise ValueError("engine exceeds low bank")
    return bytes(data), bytes(kind), names
