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
        "X=B*F-C*E;Y=C*D-A*F;Z=A*E-B*D",
        ((2, 3, 4, 1, 5, 2), *samples),
        lambda a, b, c, d, e, f: [b * f - c * e, c * d - a * f, a * e - b * d],
    )
    yield Kernel(
        "dot",
        "library-04",
        ((8, 8),),
        "ABCDEF А01 А02 А03 А04 А05 А06",
        "X А00",
        "X=A*D+B*E+C*F",
        samples,
        lambda *v: sum(a * b for a, b in zip(v[:3], v[3:])),
    )
    yield Kernel(
        "norm2",
        "library-06",
        ((8, 8),),
        "AB А01 А02",
        "X А07",
        "X=A*A+B*B",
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
            f"H=L+N-1;I=L+1;T=A[L];WHILE I<=H;IF A[L]{test}A[I];A[L]=A[I];END;I=I+1;END",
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
            f"H=L+N-1;S=L;I=L;J=S+1;REPEAT;WHILE J<=H;IF A[I]{test}A[J];T=A[J];A[J]=A[I];A[I]=T;END;J=J+1;END;I=I+1;J=I+1;UNTIL I>H",
            ARRAYS,
            lambda *v, rev=num == 14: sorted(v, reverse=rev),
        )
    yield Kernel(
        "table",
        "manual-table",
        ((3, 6),),
        "",
        "A[] А01",
        "FOR I=1 UNTIL 30;A[I]=I;END",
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
        "D=1;REPEAT;D=D+1;Q=N/D;UNTIL Q*D=N",
        ((100,), (91,), (31,), (121,)),
        lambda n: next(i for i in range(2, n + 1) if n % i == 0),
    )
    yield Kernel(
        "lcm",
        "library-08",
        ((3, 3), (5, 14)),
        "AB А01 А02",
        "X А07",
        "C=A;D=B;REPEAT;Q=C/D;R=C-D*Q;IF R#0;C=D;D=R;END;UNTIL R=0;X=A/D*B",
        ((441, 252), (13, 17), (144, 89), (15, 5)),
        lcm,
    )
    yield Kernel(
        "chebyshev",
        "library-10",
        ((4, 6), (8, 15)),
        "NX И00 А03",
        "A А01",
        "A=1;I=0;B=0;REPEAT;T=X*A*2-B;I=I+1;IF I<=N;B=A;A=T;END;UNTIL I>N",
        ((5, 1), (3, 2), (6, 2)),
        polynomial,
    )
    yield Kernel(
        "hermite",
        "library-12",
        ((5, 11),),
        "NX И00 А01",
        "T А04",
        "A=1;REPEAT;T=A*X-B*I;B=A;A=T;I=I+1;UNTIL I>=N",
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
        "R=(P-1)/15;C=P-R*15+1;R=R+1",
        ((1,), (15,), (16,), (225,)),
        lambda p: [(p - 1) // 15 + 1, (p - 1) % 15 + 2],
    )
    yield Kernel(
        "maze-direction",
        "maze",
        ((228, 230),),
        "S А05",
        "XD А05 И05",
        "X=S*7;X=X-X/997*997;D=X*4/997",
        ((1,), (142,), (143,), (996,)),
        lambda s: [7 * s % 997, (7 * s % 997) * 4 // 997],
    )
    yield Kernel(
        "laser-position",
        "laser",
        ((152, 154),),
        "P И03",
        "RC И00 И02",
        "R=(P-1)/16;C=P*3-R*48-5;R=R+1",
        ((18,), (32,), (190,)),
        lambda p: [(p - 1) // 16 + 1, 3 * ((p - 1) % 16) - 2],
    )
    yield Kernel(
        "junkyard-position",
        "junkyard",
        ((224, 225),),
        "P А01",
        "RC И03 И04",
        "R=P/25;C=(P-R*25)*2+1",
        ((0,), (25,), (324,)),
        lambda p: [p // 25, p % 25 * 2 + 1],
    )
    yield Kernel(
        "chess-square",
        "chess4",
        ((460, 461),),
        "P И09",
        "RC И10 И11",
        "R=P/10;C=P-10*R+34",
        ((21,), (54,), (98,)),
        lambda p: [p // 10, p % 10 + 34],
    )
