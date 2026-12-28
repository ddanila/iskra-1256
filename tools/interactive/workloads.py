"""Integer kernels extracted from the checked-in П7 listings.

Line spans are one-based and inclusive. Each pair of register lists maps
the FAST variables to the corresponding П7 cells in order. Array fixtures
use А02 onwards, reserving А00 and А01 for the original routines.
"""

from dataclasses import dataclass
from math import comb, factorial, lcm
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Kernel:
    name: str
    file: str
    spans: tuple
    inputs: str
    outputs: str
    body: str
    samples: tuple
    oracle: Callable

    def extract(self):
        lines = Path("software", self.file + ".txt").read_text().splitlines()
        selected = [lines[i - 1] for a, b in self.spans for i in range(a, b + 1)]
        if not all(s.startswith("#") and "ПЕЧАТЬ" not in s for s in selected):
            raise ValueError(self.file)
        return selected


def polynomial(n, x):
    # U_n(x), expressed as a sum independent of the listing's recurrence.
    return sum(
        (-1) ** k * comb(n - k, k) * (2 * x) ** (n - 2 * k) for k in range(n // 2 + 1)
    )


def hermite(n, x):
    return sum(
        (-1) ** k
        * factorial(n)
        * x ** (n - 2 * k)
        // (2**k * factorial(k) * factorial(n - 2 * k))
        for k in range(n // 2 + 1)
    )


def vectors():
    samples = ((1, 2, 3, 3, 2, 4), (2, 2, 2, 2, 2, 2), (4, 7, 9, 10, 5, 8))
    yield Kernel(
        "cross",
        "library-03",
        ((8, 10),),
        "ABCDEF А01 А02 А03 А04 А05 А06",
        "XYZ А15 А13 А14",
        "x = b * f - c * e; y = c * d - a * f; z = a * e - b * d",
        ((2, 3, 4, 1, 5, 2), *samples),
        lambda a, b, c, d, e, f: [b * f - c * e, c * d - a * f, a * e - b * d],
    )
    yield Kernel(
        "dot",
        "library-04",
        ((8, 8),),
        "ABCDEF А01 А02 А03 А04 А05 А06",
        "X А00",
        "x = a * d + b * e + c * f",
        samples,
        lambda *v: sum(a * b for a, b in zip(v[:3], v[3:])),
    )
    yield Kernel(
        "norm2",
        "library-06",
        ((8, 8),),
        "AB А01 А02",
        "X А07",
        "x = a * a + b * b",
        ((3, 4), (15, 8), (120, 160)),
        lambda a, b: a * a + b * b,
    )


def arrays():
    for num, name, test, oracle in [
        (13, "maximum", "<=", max),
        (16, "minimum", ">=", min),
    ]:
        end = 19 if num == 13 else 20
        yield Kernel(
            name,
            f"library-{num}",
            ((9, end),),
            "LN И04 И03",
            "A[] А02",
            f"h = l + n - 1; i = l + 1; t = a[l]; while i <= h; if a[l] {test} a[i]; a[l] = a[i]; end; i += 1; end",
            ARRAYS,
            lambda *v, fn=oracle: [fn(v), *v[1:]],
        )
    for num, name, test in [(14, "descending", "<="), (17, "ascending", ">=")]:
        yield Kernel(
            name,
            f"library-{num}",
            ((9, 12), (14, 28)),
            "LN И04 И03",
            "A[] А02",
            f"h = l + n - 1; s = l; i = l; j = s + 1; repeat; while j <= h; if a[i] {test} a[j]; t = a[j]; a[j] = a[i]; a[i] = t; end; j += 1; end; i += 1; j = i + 1; until i > h",
            ARRAYS,
            lambda *v, rev=num == 14: sorted(v, reverse=rev),
        )
    yield Kernel(
        "table",
        "manual-table",
        ((3, 6),),
        "",
        "A[] А01",
        "for i = 1 to 30; a[i] = i; end",
        ((),),
        lambda: list(range(1, 31)),
    )


ARRAYS = (
    (8, 1, 6, 2),
    tuple(range(1, 9)),
    tuple(range(8, 0, -1)),
    (2, 7, 2, 9, 0, 7, 0, 3),
)


def kernels():
    yield Kernel(
        "divisor",
        "library-01",
        ((3, 9),),
        "N А01",
        "D А02",
        "d = 1; repeat; d += 1; q = n / d; until q * d == n",
        ((100,), (91,), (31,), (121,)),
        lambda n: next(i for i in range(2, n + 1) if n % i == 0),
    )
    yield Kernel(
        "lcm",
        "library-08",
        ((3, 3), (5, 14)),
        "AB А01 А02",
        "X А07",
        "c = a; d = b; repeat; q = c / d; r = c - d * q; if r != 0; c = d; d = r; end; until r == 0; x = a / d * b",
        ((441, 252), (13, 17), (144, 89), (15, 5)),
        lcm,
    )
    yield Kernel(
        "chebyshev",
        "library-10",
        ((4, 6), (8, 15)),
        "NX И00 А03",
        "A А01",
        "a = 1; i = 0; b = 0; repeat; t = x * a * 2 - b; i += 1; if i <= n; b = a; a = t; end; until i > n",
        ((5, 1), (3, 2), (6, 2)),
        polynomial,
    )
    yield Kernel(
        "hermite",
        "library-12",
        ((5, 11),),
        "NX И00 А01",
        "T А04",
        "a = 1; repeat; t = a * x - b * i; b = a; a = t; i += 1; until i >= n",
        ((2, 3), (4, 5), (6, 5)),
        hermite,
    )
    yield from vectors()
    yield from arrays()
    yield Kernel(
        "maze-position",
        "maze",
        ((203, 205),),
        "P И00",
        "RC И02 И03",
        "r = (p - 1) / 15; c = p - r * 15 + 1; r += 1",
        ((1,), (15,), (16,), (225,)),
        lambda p: [(p - 1) // 15 + 1, (p - 1) % 15 + 2],
    )
    yield Kernel(
        "maze-direction",
        "maze",
        ((228, 230),),
        "S А05",
        "XD А05 И05",
        "x = s * 7; x = x - x / 997 * 997; d = x * 4 / 997",
        ((1,), (142,), (143,), (996,)),
        lambda s: [7 * s % 997, (7 * s % 997) * 4 // 997],
    )
    yield Kernel(
        "laser-position",
        "laser",
        ((152, 154),),
        "P И03",
        "RC И00 И02",
        "r = (p - 1) / 16; c = p * 3 - r * 48 - 5; r += 1",
        ((18,), (32,), (190,)),
        lambda p: [(p - 1) // 16 + 1, 3 * ((p - 1) % 16) - 2],
    )
    yield Kernel(
        "junkyard-position",
        "junkyard",
        ((224, 225),),
        "P А01",
        "RC И03 И04",
        "r = p / 25; c = (p - r * 25) * 2 + 1",
        ((0,), (25,), (324,)),
        lambda p: [p // 25, p % 25 * 2 + 1],
    )
    yield Kernel(
        "chess-square",
        "chess4",
        ((460, 461),),
        "P И09",
        "RC И10 И11",
        "r = p / 10; c = p - 10 * r + 34",
        ((21,), (54,), (98,)),
        lambda p: [p // 10, p % 10 + 34],
    )
