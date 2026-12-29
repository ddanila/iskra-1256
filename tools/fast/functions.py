"""Write the programs and coefficients of examples/fast/lib/functions.asm.

A program is a list of operations on F, the working number of fraction.asm. Each
takes a memory 0 to 4 or a constant. fr_run carries them out. The polynomials go
through the Chebyshev nodes of their interval, which is within a few units of the
ninth digit of the best ones.
"""

import re
from decimal import ROUND_HALF_UP, Context, Decimal, localcontext
from pathlib import Path

LIBRARY = Path("examples/fast/lib/functions.asm")
OPS = {s: i for i, s in enumerate("add sub mul div lod sto quarter".split(), 1)}
EIGHT = Context(prec=8, rounding=ROUND_HALF_UP)
DIGITS = 50


def cosine(x):
    total, term, n = Decimal(1), Decimal(1), 0
    while abs(term) > Decimal(10) ** -DIGITS:
        n += 2
        term = -term * x * x / (n * (n - 1))
        total += term
    return total


def arctangent(x):
    total, power, n = Decimal(0), x, 1
    while abs(power) > Decimal(10) ** -DIGITS:
        total += power / n if n % 4 == 1 else -power / n
        power, n = power * x * x, n + 2
    return total


PI = 4 * (4 * arctangent(Decimal(1) / 5) - arctangent(Decimal(1) / 239))


def fit(function, low, high, count):
    """Coefficients from the constant up."""
    low, high = Decimal(low), Decimal(high)
    rows = []
    for k in range(count):
        t = cosine(PI * (2 * k + 1) / (2 * count))
        x = (low + high + (high - low) * t) / 2
        rows.append([x**i for i in range(count)] + [function(x)])
    for i in range(count):
        pivot = max(range(i, count), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for r in range(count):
            if r != i:
                rows[r] = [
                    a - rows[r][i] * b for a, b in zip(rows[r], rows[i], strict=True)
                ]
    return [row[-1] for row in rows]


def series(term):
    """The sum of term(n, z) for n = 0, 1 ..."""

    def value(z):
        total, n = Decimal(0), 0
        while True:
            part = term(n, z)
            total += part
            n += 1
            if abs(part) < Decimal(10) ** -DIGITS and n > 3:
                return total

    return value


def rest(first):
    """(sin r / r - 1) / z for z = r * r if first is 2, or (cos r - 1) / z if it is 1."""

    def value(z):
        total, factor, n = Decimal(0), Decimal(1), first
        while abs(factor) > Decimal(10) ** -DIGITS:
            factor = -factor / (n * (n + 1))
            total += factor
            factor *= z
            n += 2
        return total

    return value


def tangent_rest(w):
    """(atanh s / s - 1) / w for w = s * s. With -s * s it is the arc tangent."""
    return series(lambda n, w: w**n / (2 * n + 3))(w)


def horner(coefficients, memory):
    """The value of a polynomial in the number of a memory."""
    *rest, last = [str(EIGHT.plus(c)) for c in coefficients]
    return f"lod {last} " + " ".join(f"mul {memory}m add {c}" for c in rest[::-1])


def programs():
    """Memories have an m after their number."""
    with localcontext() as context:
        context.prec = DIGITS + 20
        # The nearest multiple of a right angle comes off in two parts. The first is
        # short, so that its product is exact. The number of right angles ends the
        # digits of the sum with 30000000.
        big, right, first = "30000000", PI / 2, Decimal("1.5707")
        reduce = (
            f"sto 0m mul {1 / right} add {big} quarter sub {big} sto 1m"
            f" mul {-first} add 0m sto 0m lod 1m mul {first - right} add 0m"
            " sto 0m mul 0m sto 1m"
        )
        limit = (PI / 4) ** 2
        sine = f"{horner(fit(rest(2), 0, limit, 4), 1)} mul 1m mul 0m add 0m"
        cosine = f"{horner(fit(rest(1), 0, limit, 4), 1)} mul 1m add 1"
        # The inverse tangent of memory 0, whose square changes its sign before.
        inverse = (
            f"sto 1m {horner(fit(tangent_rest, '-0.27', 0, 7), 1)} mul 1m mul 0m add 0m"
        )
    return (
        dict(
            reduce=reduce,
            sine=sine,
            cosine=cosine,
            keep="sto 2m",
            over="sto 0m lod 2m div 0m",
            whole=f"add {big} quarter sub {big} sub 2m",
        ),
        dict(
            # (F - 1) / (F + 1)
            turn="sto 0m add 1 sto 1m lod 0m sub 1 div 1m",
            reciprocal="sto 0m lod -1 div 0m",
            square="sto 0m mul 0m",
            inverse=inverse,
            # None, one or two times 45 degrees more.
            angle=f"add {PI / 4} " * 2,
        ),
    )


def logarithms():
    """The third table, 16 digits each."""
    with localcontext() as context:
        context.prec = DIGITS
        ten = Decimal(10).ln()
        factors = [(1 + Decimal(10) ** -k).ln() for k in range(8)]
        scaled = [ten.scaleb(13), ten.scaleb(15), *(f.scaleb(15) for f in factors)]
        digits = (f"{int(n.to_integral_value()):016d}" for n in scaled)
        return b"".join(bytes.fromhex(d)[::-1] for d in digits)


def number(text):
    """The five bytes of a constant."""
    x = EIGHT.create_decimal(text)
    if not x:
        return bytes(5)
    digits = f"{int(abs(x).scaleb(7 - x.adjusted())):08d}"
    first = (128 if x < 0 else 0) | x.adjusted() & 127
    return bytes([first, *(int(digits[i : i + 2], 16) for i in (6, 4, 2, 0))])


def encode(text):
    words = text.split()
    code = bytearray()
    while words:
        op = OPS[words.pop(0)] << 4
        if op == OPS["quarter"] << 4:
            code.append(op + 1)
            continue
        value = words.pop(0)
        if memory := re.fullmatch(r"(\d)m", value):
            code.append(op + 1 + int(memory[1]))
        else:
            code.append(op)
            code += number(value)
    return bytes(code) + b"\0"


def tables():
    """The bytes of the tables and where each program starts, the second at 256."""
    starts, codes = {}, []
    for half, group in enumerate(programs()):
        code = b""
        for name, text in group.items():
            starts[name] = half * 256 + len(code)
            code += encode(text)
        codes.append(code)
    return [*codes, logarithms()], starts


def write():
    """Put the tables and the starts into the library."""
    codes, starts = tables()
    text = LIBRARY.read_text()
    for i, code in enumerate(codes, 1):
        rows = [
            "    .byte " + ", ".join(f"${b:02X}" for b in code[at : at + 16])
            for at in range(0, len(code), 16)
        ]
        text = re.sub(
            rf"(?s)(; Table {i}\n).*?(\.endproc)",
            lambda m, rows=rows: m[1] + "\n".join(rows) + "\n" + m[2],
            text,
        )
    text = re.sub(
        r"ADDI \d+( +; start of (\w+)(?: \+ (\d+))?\n)",
        lambda m: f"ADDI {starts[m[2]] % 256 + int(m[3] or 0)}{m[1]}",
        text,
    )
    return text


if __name__ == "__main__":
    LIBRARY.write_text(write())
