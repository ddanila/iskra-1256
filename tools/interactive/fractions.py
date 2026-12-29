"""Check the fraction library against exact decimal arithmetic, and time it.

The four operations must round the exact result to eight digits, half up. The error
of a function is counted in units of the last of its eight digits. П7 calculates the
same functions for comparison.
"""

import random
import re
from concurrent.futures import ThreadPoolExecutor
from decimal import ROUND_HALF_UP, Context, Decimal, localcontext
from functools import cache

from .. import assembler
from ..console import display
from ..console import encode as key
from ..fast.functions import PI, arctangent, cosine
from ..fast.runtime import ROOT, execute
from .observer import run
from .rom import fraction
from .rom.arithmetic import length, local

EIGHT = Context(prec=8, rounding=ROUND_HALF_UP)
PAIRS = 375  # in 15 pages of 25 pairs


def pack(x):
    """The five bytes of a number, rounded to eight digits."""
    x = EIGHT.plus(Decimal(x))
    power = x.adjusted()
    if not x or power < -64:
        return bytes(5)
    digits = f"{int(abs(x).scaleb(7 - power)):08d}"
    pairs = (int(digits[i : i + 2], 16) for i in (6, 4, 2, 0))
    return bytes([128 * (x < 0) | power & 127, *pairs])


def unpack(b):
    power = (b[0] & 127 ^ 64) - 64
    size = Decimal("".join(f"{v:02x}" for v in b[:0:-1])).scaleb(power - 7)
    return -size if b[0] & 128 else size


def fetch(at):
    one = "ADD A6\nPAGE\nADD [A7]\nST B0\nPAGE\nADD B0\nST [{}]\nADD A7\nADDK.ST 1\n"
    return "".join(one.format(at + i) for i in range(5))


@cache
def image(call):
    """A program that applies code to each pair. A6 is the page and A7 the place."""
    keep = "".join(
        f"ADD [{2 + i}]\nST B0\nADD A6\nPAGE\nADD B0\nST [A7]\nPAGE\nADD A7\nADDK.ST 1\n"
        for i in range(5)
    )
    source = f"""ADDK 1
ST A6
page:
ST A7
one:
{fetch(2)}{fetch(10)}ADD A6
ST [$38]
ADD A7
ST [$39]
{call}
ADD [$38]
ST A6
ADD [$39]
ADDI 246
ST A7
{keep}ADD A7
ADDI 5
ST A7
ADD A7
XORI 250
BNW1 one
ADD A6
ADDK.ST 1
ADD A6
XORI 16
BNW1 page
done:
JMP done
"""
    routines = [(n, local(n, body)) for n, body in fraction.library()]
    used = [256] + [0] * 31
    for _, text in sorted(routines, key=lambda r: -length(r[1])):
        size = length(text)
        page = next(p for p, n in enumerate(used) if n + size <= 256)
        source += f".org {256 * page + used[page]}\n{text}\n"
        used[page] += size
    source = re.sub(r"(?m)^\s*CALL (\w+)", r"CALL13 \1 & $1FFF", source)
    data, kind, _, _, names = assembler.assemble(source)
    return bytes(data), bytes(kind), {"DONE": names["DONE"]}


def results(call, pairs):
    """The five bytes in F after each pair in F and G, and the time of all."""
    found, ticks = [], 0
    for first in range(0, len(pairs), PAIRS):
        part = pairs[first : first + PAIRS]
        ram = bytearray(4096)
        places = [256 * (1 + i // 25) + 10 * (i % 25) for i in range(PAIRS)]
        rest = [(1, 1)] * (PAIRS - len(part))
        for at, (a, b) in zip(places, [*part, *rest], strict=True):
            ram[at : at + 10] = pack(a) + pack(b)
        stats, after, _ = run(image(call), bytes(ram))
        ticks += stats["ticks"]
        found += [after[at : at + 5] for at in places[: len(part)]]
    return found, ticks


def milliseconds(call, pairs):
    """The mean time of one call. The number of pairs is a multiple of PAIRS."""
    _, ticks = results(call, pairs)
    return (ticks - results("", pairs)[1]) / len(pairs) / 10000


# References with more digits than the results need.


def sine(x):
    with localcontext() as c:
        c.prec = 60
        turn = (x / (2 * PI)).to_integral_value()
        return cosine(x - 2 * turn * PI - PI / 2)


def atan(x):
    with localcontext() as c:
        c.prec = 60
        y, halves = abs(x), 0
        while y > Decimal("0.05"):
            y, halves = y / (1 + (1 + y * y).sqrt()), halves + 1
        return (arctangent(y) * 2**halves).copy_sign(x)


def near(rng, *sizes):
    return EIGHT.plus(Decimal(rng.uniform(-1, 1) * rng.choice(sizes)))


def positive(rng):
    return EIGHT.plus(Decimal(10 ** rng.uniform(-9, 9)))


ANGLES = (1, 3, 3, 7, 7, 100)
# The reference, random arguments and what П7 calls the function of A00.
FUNCTIONS = {
    "sin": (sine, lambda rng: near(rng, *ANGLES), "А00SIN"),
    "cos": (lambda x: sine(x + PI / 2), lambda rng: near(rng, *ANGLES), "А00COS"),
    "tan": (
        lambda x: sine(x) / sine(x + PI / 2),
        lambda rng: near(rng, *ANGLES),
        "А00TAN",
    ),
    "atan": (atan, lambda rng: near(rng, 0.3, 1, 5, 1000), "А00ARC TAN"),
    "sqrt": (lambda x: x.sqrt(), positive, "А00SQR"),
    "ln": (lambda x: x.ln(), positive, "А00LN"),
    "exp": (lambda x: x.exp(), lambda rng: near(rng, 0.01, 1, 3, 20, 140), "А00EXP"),
}
OPERATIONS = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "mul": lambda a, b: a * b,
    "div": lambda a, b: a / b,
}


def operand(rng):
    """Numbers of all sizes, with few digits, with nines and near each other."""
    pick = rng.random()
    if pick < 0.1:
        return Decimal(rng.randrange(-20, 20))
    if pick < 0.25:
        return Decimal(99999999 - rng.randrange(3)).scaleb(rng.randrange(-12, 3))
    digits = rng.choice([1, 2, 3, 8, 8, 8])
    size = Decimal(rng.choice([1, -1]) * rng.randrange(1, 10**digits))
    return size.scaleb(rng.randrange(-14, 8) if pick < 0.9 else rng.randrange(-60, 50))


def operands(name, rng, count):
    pairs = []
    while len(pairs) < count:
        a, b = operand(rng), operand(rng)
        if rng.random() < 0.1:
            b = a * rng.choice([1, -1])
        if name == "div" and not b:
            continue
        if OPERATIONS[name](a, b).adjusted() < 63:
            pairs.append((a, b))
    return pairs


def wrong(name, pairs):
    """The pairs whose result is not the exact one, rounded."""
    found, _ = results("CALL fr_" + name, pairs)
    with localcontext() as c:
        c.prec = 200
        return [
            pair
            for pair, got in zip(pairs, found, strict=True)
            if got != pack(OPERATIONS[name](*pair))
        ]


def error(got, want):
    """The distance in units of the last digit."""
    return float(abs(got - want) / Decimal(10) ** (want.adjusted() - 7))


def errors(name, count, seed=1):
    reference, argument, _ = FUNCTIONS[name]
    rng = random.Random(seed)
    values = [x for x in (argument(rng) for _ in range(count)) if x]
    found, _ = results("CALL fr_" + name, [(x, 1) for x in values])
    return [
        error(unpack(got), reference(x)) for x, got in zip(values, found, strict=True)
    ]


def p7(body, x):
    """П7's result, all eight digits of it, and the time of the program."""
    folder = ROOT.parent / "functional"
    rows = [f"{x:f}=>А00", 'ПЕЧАТЬ("!",)', body, 'ПЕЧАТЬ("!",А01(12.8),)', "СТОП"]
    stats, _, crt = execute(
        *((folder / name).read_bytes() for name in ("p7.bin", "valid.bin")),
        bytes(4096),
        0x21E5,
        0x20ED,
        keys=b"".join(key(s) for s in [*("#" + r for r in rows), "СЧЕТ"]),
    )
    shown = re.search(r"!\s*!\s*(-?[ .\d]+)", display(crt).split("CЧET")[-1])
    return Decimal(shown[1].replace(" ", "")), stats["ticks"]


def compare(name, count=16):
    """П7's greatest error and its time. The results have 1 to 8 decimals."""
    reference, _, body = FUNCTIONS[name]
    rng = random.Random(3)
    values = [Decimal(str(round(rng.uniform(0.12, 6), 6))) for _ in range(count)]
    found = [p7(body + "=>А01", x) for x in values]
    empty = [p7("А00=>А01", x)[1] for x in values]
    # Below 0.1 eight decimals are fewer than eight digits.
    worst = max(
        error(got, reference(x))
        for (got, _), x in zip(found, values, strict=True)
        if abs(reference(x)) >= Decimal("0.1")
    )
    ticks = sum(t for _, t in found) - sum(empty)
    return worst, ticks / count / 10000


def main():
    rng = random.Random(1)
    for name in OPERATIONS:
        pairs = operands(name, rng, 4 * PAIRS)
        bad = wrong(name, pairs)
        time = milliseconds("CALL fr_" + name, pairs)
        print(f"{name:5} {len(bad)} of {len(pairs)} wrong, {time:.1f} ms")
    with ThreadPoolExecutor(6) as pool:
        others = {name: pool.submit(compare, name) for name in FUNCTIONS}
        print("\n      greatest, mean error    ms     П7: greatest    ms")
        for name, (_, argument, _) in FUNCTIONS.items():
            sizes = errors(name, 4 * PAIRS)
            pairs = [(argument(rng), 1) for _ in range(PAIRS)]
            time = milliseconds("CALL fr_" + name, pairs)
            worst, slow = others[name].result()
            print(
                f"{name:5} {max(sizes):8.2f} {sum(sizes) / len(sizes):10.2f}"
                f" {time:9.0f} {worst:12.2f} {slow:9.0f}"
            )


if __name__ == "__main__":
    main()
