"""Arithmetic, keyboard and display routines of the resident ROM.

A binary routine takes B1:B0 and B3:B2 and leaves its result in B1:B0.
"""

import re
from pathlib import Path

from ...fast.layout import size
from .codes import OPERATOR, SIGNED, SLOW

COMPARISONS = ("eq", "ne", "lt", "gt", "le", "ge")
ARITHMETIC = ("add", "sub", *COMPARISONS)


CODES = OPERATOR | SIGNED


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
    if op in COMPARISONS:
        return (
            "ADD B1\nSUB B3\nXORI 0\nBW1 low\n"
            + compare(op, "B1", "B3", "yes", "no")
            + "low:\n"
            + compare(op, "B0", "B2", "yes", "no")
            + "yes:\nADDK 1\nno:\nST B0\nST B1\nRET"
        )
    raise ValueError(op)


def support():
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
    for op in ARITHMETIC:
        yield "fn_" + op, binary(op)
    root = Path("examples/fast")
    yield "key", library("keyboard", "read_key")
    yield "arm", library("keyboard", "arm")
    product = (root / "numeric/product.asm").read_text().split("product:")[1]
    yield "product", product.replace("ADDI 20", "ADDI 16")
    # From the assembly Mandelbrot kernel.
    src = (root / "numeric/mandelbrot.asm").read_text()
    radius = src.split("radius:")[1].split(".org")[0]
    yield "align", src.split("align:")[1].split("update:")[0]
    setup = "ADD B0\nST BB\nADD B1\nST BC\nADD B2\nST BD\nADD B3\nST BE\n"
    # Both take the operands without their signs.
    sizes, check = radius.split("check:")
    yield "sized", setup + sizes + "check:\nRET"
    yield "radius", check
    yield "fn_norm", "CALL sized\nCALL radius\nADD BF\nST B0\nST B1\nRET"
    yield (
        "fn_qmul",
        """CALL sized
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
                else int(s.split()[1])
                if s.startswith(".room")
                else 2
                if s.startswith(("DISPATCH", "CALL13"))
                else size(s)
            )
    return total


def masks():
    """B6 = B4 and B5. No instruction combines two cells, so each half of B5
    selects one of 16 instructions with a constant."""
    text = "page 0\nset A5 37\nADD B5\nANDI 15\nDISPATCH page(mask)\n.byte "
    text += ",".join(f"lo(mask_low{k})" for k in range(16)) + "\n"
    text += "".join(f"low{k}:\nADD B4\nANDI {k}\nJMP rest\n" for k in range(1, 16))
    text += "low0:\nrest:\nST B6\nADD.H [A5]\nDISPATCH page(mask)\n.byte "
    text += ",".join(f"lo(mask_high{k})" for k in range(16)) + "\n"
    text += "".join(
        f"high{k}:\nADD B4\nANDI {16 * k}\nJMP join\n" for k in range(1, 16)
    )
    return text + "high0:\njoin:\nADD B6\nST B6\npage A4\nRET"


def signed():
    """Operators that ordinary expressions do not use. B8 holds the code."""
    yield (
        "slow",
        "ADD B8\nANDI 31\nDISPATCH page(slow)\n.byte "
        + ",".join(
            f"lo(slow_{n})" if n else "0"
            for n in [
                next((s for s in (*SLOW, *SIGNED) if CODES[s] & 31 == i), None)
                for i in range(OPERATOR["pow"] + 1)
            ]
        )
        + "\n"
        + "slt:\nlt:\nCALL flip\ngo fn_lt\n"
        + "".join(f"{op}:\nCALL flip\ngo fn_{op}\n" for op in ("gt", "le", "ge"))
        + """shr:
lt B1 128 plain
CALL invert
CALL fn_shr
go invert
plain:
go fn_shr
div:
go sdivide
mod:
go smodulo
pow:
go power""",
    )
    yield (
        "flip",
        "".join(f"ADD {b}\nXORI 128\nST {b}\n" for b in ("B1", "B3")) + "RET",
    )
    yield (
        "invert",
        "".join(f"ADD {b}\nXORI 255\nST {b}\n" for b in ("B0", "B1")) + "RET",
    )
    # Divide without signs. B7 has that of the dividend and B9 of the quotient.
    yield (
        "sizes",
        """set B7
set B9
lt B3 128 second
CALL negate
inc B9
second:
lt B1 128 ready
CALL fr_turn
inc B7
ADD B9
XORI 1
ST B9
ready:
go split""",
    )
    yield (
        "sdivide",
        """CALL sizes
set B7 B9
turn:
eq B7 0 done
go fr_turn
done:
RET""",
    )
    yield (
        "smodulo",
        """CALL sizes
set B0 B4
set B1 B5
go sdivide_turn""",
    )
    # Square for each bit of the exponent from the top, and multiply for a one.
    yield (
        "power",
        """ge B3 128 bad
set A2 B0
set A5 B1
set B7 B2
set B9 B3
set B0 1
set B1
set BC 16
loop:
ne B1 0 square
eq B0 1 shift
square:
set B2 B0
set B3 B1
CALL fn_mul
shift:
set BD B9
ADD B9
ADD B9
ST B9
ADD B7
ADD B7
ST B7
BW2 carry
JMP test
carry:
inc B9
test:
lt BD 128 next
set B2 A2
set B3 A5
CALL fn_mul
next:
dec BC
ne BC 0 loop
RET
bad:
fail 3""",
    )


def library(file, start):
    """A procedure of FAST, for a program that calls it with registers set."""
    text = Path("examples/fast/lib", file + ".asm").read_text()
    text = text.split(".proc " + start + "\n")[1].split(".endproc")[0]
    return "\n".join(
        l.replace(".wait", "wait")
        for l in text.splitlines()
        if not l.startswith(".") or l.startswith(".wait")
    )


def routines():
    """Shorter work for small numbers, which most programs use."""
    # paper holds the device of OUTPUT, less the display.
    yield (
        "put",
        "ne paper 0 other\n" + library("display", "put") + "\nother:\ngo sheet",
    )
    # A printer takes each byte as the last of its line, once it is ready.
    yield (
        "sheet",
        """ADD paper
XORI 5
CALL choose
ready:
ADDK 4
IO
ST BF
eq BF 1 ready
ne BF 2 absent
lt B0 96 sent
ADDI 128
sent:
ADD B0
XCHG
ANDI 0
ADDI 10
IO
ANDI 0
RET
absent:
go choose_missing""",
    )
    # Select the device in ACC. A missing one stops the program, as in П7.
    yield (
        "choose",
        """XCHG
ANDI 0
IO
BNW1 missing
RET
missing:
fail 14""",
    )
    yield from signed()
    yield "mask", masks()
    # x or y = x + y - (x and y), and one more time for xor.
    for name, low, high in (
        ("fn_band", "set B0 B6", "set B1 B6"),
        ("fn_bor", "ADD B0\nADD B2\nSUB B6\nST B0", "ADD B1\nADD B3\nSUB B6\nST B1"),
        (
            "fn_bxor",
            "ADD B0\nADD B2\nSUB B6\nSUB B6\nST B0",
            "ADD B1\nADD B3\nSUB B6\nSUB B6\nST B1",
        ),
    ):
        yield (
            name,
            f"""set B4 B0
set B5 B2
CALL mask
{low}
set B6
eq B1 0 upper
eq B3 0 upper
set B4 B1
set B5 B3
CALL mask
upper:
{high}
RET""",
        )
    yield (
        "fn_mul",
        """eq B3 0 short
eq B1 0 swap
set B8 16
JMP start
swap:
set B6 B0
set B0 B2
set B1 B3
set B2 B6
short:
set B3 B2
set B2
set B8 8
set B4
set B5
skip:
ge B3 128 loop
ADD B3
ADD B3
ST B3
dec B8
ne B8 0 skip
JMP none
start:
set B4
set B5
loop:
ADD B5
ADD B5
ST B5
ADD B4
ADD B4
ST B4
BW2 carry
bit:
ADD B3
ADD B3
ST B3
BW2 plus
low:
ADD B2
ADD B2
ST B2
BW2 up
next:
dec B8
ne B8 0 loop
none:
set B0 B4
set B1 B5
RET
carry:
inc B5
JMP bit
up:
inc B3
JMP next
plus:
ADD B4
ADD B0
ST B4
BW2 more
JMP high
more:
inc B5
high:
ADD B5
ADD B1
ST B5
JMP low""",
    )
    count = """ne B3 0 clear
ge B2 16 clear
lt B2 8 loop
"""
    yield (
        "fn_shl",
        count
        + """set B1 B0
set B0
dec B2 8
loop:
eq B2 0 done
CALL doubleword
dec B2
JMP loop
clear:
set B0
set B1
done:
RET""",
    )
    # Right by n is left by 8 - n and then a byte to the right.
    yield (
        "fn_shr",
        count
        + """set B0 B1
set B1
dec B2 8
loop:
eq B2 0 done
set B4
left:
ADD B4
ADD B4
ST B4
CALL doubleword
ADD B4
ADD B5
ST B4
inc B2
ne B2 8 left
set B0 B1
set B1 B4
RET
clear:
set B0
set B1
done:
RET""",
    )
    # B1:B0 / B3:B2, with the remainder in B5:B4.
    yield (
        "split",
        """set B5
ne B3 0 wide
eq B2 0 zero
set B6 16
set B4
ge B1 B2 loop
set B4 B1
set B1 B0
set B0
set B6 8
ne B4 0 loop
skip:
ge B1 128 loop
ADD B1
ADD B1
ST B1
dec B6
ne B6 0 skip
RET
loop:
ADD B0
ADD B0
ST B0
BW2 carry0
next0:
ADD B1
ADD B1
ST B1
BW2 carry1
ADD B4
ADD B4
JMP shifted
carry1:
ADD B4
ADD B4
ST B4
BW2 over
inc B4
JMP compare
over:
inc B4
JMP take
shifted:
ST B4
BW2 take
compare:
lt B4 B2 less
take:
ADD B4
SUB B2
ST B4
inc B0
less:
dec B6
ne B6 0 loop
RET
carry0:
ge B1 128 both
ADD B1
ADD B1
ADDK 1
ST B1
ADD B4
ADD B4
JMP shifted
both:
ADD B1
ADD B1
ADDK 1
ST B1
JMP carry1
wide:
go widesplit
zero:
fail 11""",
    )
    # The quotient fits a byte, so the high byte is the first remainder.
    yield (
        "widesplit",
        """set B4 B1
set B1
set B6 8
loop:
ADD B5
ADD B5
ST B5
ADD B4
ADD B4
ST B4
BW2 carry1
next1:
ADD B0
ADD B0
ST B0
BW2 carry2
next2:
lt B5 B3 less
ne B5 B3 take
lt B4 B2 less
take:
ADD B4
SUB B2
ST B4
BW2 clean
dec B5
clean:
ADD B5
SUB B3
ST B5
inc B0
less:
dec B6
ne B6 0 loop
RET
carry1:
inc B5
JMP next1
carry2:
inc B4
JMP next2""",
    )
