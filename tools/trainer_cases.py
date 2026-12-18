"""Small stock trainer programs and independent expected results."""

import math
import operator
import random
from dataclasses import dataclass

from .trainer import contacts, program
from .trainer_catalog import exercises

ALGOL = "ALGOL 60"
FORTRAN = "FORTRAN IV"


@dataclass(frozen=True)
class Case:
    name: str
    lang: str
    source: str
    expected: tuple = ()
    error: str = ""
    marker: str = ""
    keys: str = "<DISPLAY>"
    ram: int = 4
    paper: str = ""

    def stream(self):
        text = program(self.source) if self.source else ""
        return [f"{k:02x}" for k in contacts(text + self.keys)]


def algol(body, declarations="REAL A;"):
    return f"BEGIN\n{declarations}\n{body};\nВЫВОД(A)\nEND"


def fortran(body, fmt="E14.6"):
    return f"PROGRAM\n{body}\nWRITE(7,1)A\n1FORMAT({fmt})\nSTOP\nEND"


def expression(lang, text):
    return algol("A:=" + text) if lang == "a" else fortran("A=" + text)


FUNCTIONS = {
    "ARCSIN": math.asin,
    "ARCCOS": math.acos,
    "ARCTAN": math.atan,
    "SH": math.sinh,
    "CH": math.cosh,
    "TH": math.tanh,
    "SQRT": math.sqrt,
    "EXP": math.exp,
    "SIN": math.sin,
    "COS": math.cos,
    "TAN": math.tan,
    "LN": math.log,
    "ABS": abs,
    "SIGN": lambda x: (x > 0) - (x < 0),
    "ENTIER": math.floor,
}


def cases():
    yield from algorithms()
    targets = {
        "euler": (sum(1 / (i * 2**i) for i in range(1, 14)),),
        "triangle": (0, 1),
        "fortran-common": (6,),
        "algol-precision": (math.sin(48 - 3 / 9),),
        "algol-sort": (5, 12345),
        "fortran-sort": (12345,),
        "algol-procedure": (50,),
        "fortran-call": (50,),
        "algol-primes": (15,),
        "fortran-primes": (15,),
    }
    for item in exercises():
        yield Case(
            item["id"],
            "a" if item["language"] == ALGOL else "f",
            "\n".join(item["lines"]),
            targets[item["id"]],
            keys=item.get("modeKeys", "") + "<DISPLAY>",
        )
    for lang in "af":
        for name, fn in FUNCTIONS.items():
            args = [-1, -0.5, 0, 0.5, 1, 1.5, 3.25]
            if name in ("ARCSIN", "ARCCOS"):
                args = [-1, -0.75, -0.5, 0, 0.5, 0.75, 1]
            if name in ("SQRT", "LN"):
                args = [0.01, 0.125, 0.5, 1, 2, 9, 100]
            for i, x in enumerate(args):
                yield Case(
                    f"{lang}-{name.lower()}-{i}",
                    lang,
                    expression(lang, f"{name}({x:.4f})"),
                    (fn(x),),
                )
        for i, (text, value) in enumerate(
            [
                ("7./2", 3.5),
                ("2+3*4", 14),
                ("(2+3)*4", 20),
                ("2**3", 8),
                ("2.**(-3)", 0.125),
                ("1.1**2.5", 1.1**2.5),
                ("1.25E-3", 0.00125),
                ("0.001E3", 1),
                ("123.5-123.49", 0.01),
                ("-3+1", -2),
                ("3-7", -4),
                ("99999+1.", 100000),
                ("(2.5+3.5)/4", 1.5),
                ("3.**0", 1),
                ("1.0E-30*1.0E30", 1),
                ("SQRT(ABS(-16.))", 4),
                ("LN(EXP(2.))", 2),
                ("SIN(0.7)**2+COS(0.7)**2", 1),
            ]
        ):
            yield Case(f"{lang}-expr-{i}", lang, expression(lang, text), (value,))
        for i, (text, error) in enumerate(
            [
                ("1/0", "0115"),
                ("SQRT(-1)", "0120"),
                ("LN(-1)", "0121"),
                ("ARCSIN(2)", "0125"),
                ("ARCCOS(-2)", "0126"),
                ("EXP(999)", "0122"),
                ("0**0", "0116"),
                ("0**(-1)", "0115"),
                ("(-2)**0.5", "0116"),
                ("1E99*1E99", "0114"),
                ("1E-90*1E-90", "0127"),
                ("(1+2", "2116"),
                ("1+", "2065"),
                ("2+*2", "2065"),
                ("X", "0050" if lang == "a" else "0076"),
                ("LOG(1)", "0050" if lang == "a" else "0074"),
            ]
        ):
            if lang == "f" and text == "0**(-1)":
                # Observed FORTRAN integer shortcut. This is a hardware
                # prediction, not a mathematical reference value.
                yield Case("f-negative-zero-base", lang, expression(lang, text), (0,))
            else:
                yield Case(f"{lang}-error-{i}", lang, expression(lang, text), error=error)
        for op, fn in [
            ("=", operator.eq),
            ("#", operator.ne),
            ("<", operator.lt),
            (">", operator.gt),
            ("<=", operator.le),
            (">=", operator.ge),
        ]:
            for i in (0, 1, 2):
                body = f"IF {i}{op}1 THEN A:=1 ELSE A:=0"
                code = (
                    algol(body) if lang == "a" else fortran(f"A=0.\nIF({i}{op}1)A=1.")
                )
                yield Case(f"{lang}-{fn.__name__}-{i}", lang, code, (int(fn(i, 1)),))
        for i, v in enumerate(["0", "-12", "3.25", "1.25E-2", "42", "0.125"]):
            code = (
                algol("ВВОД(A);A:=A*2") if lang == "a" else fortran("READ(5)A\nA=A*2")
            )
            yield Case(
                f"{lang}-input-{i}", lang, code, (float(v) * 2,), keys=f"<DISPLAY>{v} "
            )
    for op, fn in [
        ("AND", operator.and_),
        ("OR", operator.or_),
        ("IMPL", lambda x, y: not x or y),
        ("EQUIV", operator.eq),
    ]:
        for i in range(4):
            x, y = bool(i & 2), bool(i & 1)
            code = algol(
                f"B:={x} {op} {y};A:=IF B THEN 1 ELSE 0".upper(), "BOOLEAN B;REAL A;"
            )
            yield Case(f"a-{op.lower()}-{i}", "a", code, (int(fn(x, y)),))
    for i, fmt in enumerate(["F12.5", "F5.1", "I6", "2X,F7.2", "F15.6", "E14.6"]):
        yield Case(
            f"f-format-{i}",
            "f",
            fortran("A=-12.5", fmt),
            (-12 if fmt == "I6" else -12.5,),
        )
    yield Case("f-field-overflow", "f", fortran("A=-12.5", "F3.1"), marker="$$$")
    for i in (1, 2, 3):
        body = f"A={i - 2}.\nIF(A)2,3,4\n2A=1.\nGO TO5\n3A=2.\nGO TO5\n4A=3."
        yield Case(
            f"f-arithmetic-if-{i}", "f", fortran(body).replace("WRITE", "5WRITE"), (i,)
        )
    for i, (decl, body, value) in enumerate(
        [
            ("INTEGER I;REAL A;", "A:=0;FOR I:=1,2,4 DO A:=A+I", 7),
            ("INTEGER I;REAL A;", "A:=0;FOR I:=3 STEP -1 UNTIL 1 DO A:=A+I", 6),
            ("REAL A;", "A:=0;GO TO L;A:=1;L:A:=A+2", 2),
            ("REAL A;", "A:=0;BEGIN REAL X;X:=3;A:=X END", 3),
            ("REAL A;", "A:=IF NOT FALSE THEN 1 ELSE 0", 1),
            ("BOOLEAN ARRAY X[1:3];REAL A;", "X[1]:=TRUE;A:=IF X[1] THEN 1 ELSE 0", 1),
            ("ARRAY X[0:2,1:3];REAL A;", "X[1,2]:=7;A:=X[1,2]", 7),
            ("INTEGER ARRAY X[1:3];REAL A;", "X[1]:=1;A:=X[1]", 1),
            ("INTEGER I;REAL A;", "A:=0;I:=0;FOR I:=I+1 WHILE I<5 DO A:=A+I", 10),
        ]
    ):
        yield Case(f"a-control-{i}", "a", algol(body, decl), (value,))
    for k, n in [
        ("TRAN", "0002"),
        ("EDIT", "0001"),
        ("DEBUG", "0007"),
        ("TRACE", "0006"),
        ("EXEC", "0005"),
        ("D-RUN", "0004"),
        ("SUPPRES", "0011"),
    ]:
        yield Case(
            "key-" + k.lower(),
            "a",
            algol("A:=2"),
            (2,),
            marker=f"!{n} {k}",
            keys=f"<DISPLAY><{k}>",
        )
    for k, n in [("RECORD", "0143"), ("RECALL", "0265")]:
        yield Case("cold-" + k.lower(), "cold", "", error=n, keys=f"<{k}>")


def candidates(seed, count):
    """Bounded syntax trees with independent evaluation and no external input."""
    rng = random.Random(seed)

    def tree(depth):
        if not depth:
            value = rng.randint(1, 9)
            return f"{value}.0", value
        a, x = tree(depth - 1)
        if rng.randrange(3) == 0:
            op = rng.choice(["ABS", "COS", "SIN", "ARCTAN", "ENTIER", "SIGN"])
            return f"{op}({a})", FUNCTIONS[op](x)
        b, y = tree(depth - 1)
        sym, fn = rng.choice(
            [
                ("+", operator.add),
                ("-", operator.sub),
                ("*", operator.mul),
                ("/", operator.truediv),
            ]
        )
        if sym == "/" and abs(y) < 0.1:
            sym, fn = "+", operator.add
        return f"({a}{sym}{b})", fn(x, y)

    for i in range(count):
        lang = "af"[i % 2]
        text, value = tree(rng.randint(1, 3))
        yield Case(f"search-{seed}-{i}", lang, expression(lang, text), (value,))


def algorithms():
    # Keep one scalar observable per kernel so an echo cannot pass as a result.
    for name, declarations, a, f, answer in [
        (
            "fibonacci",
            "INTEGER I;REAL A,B,T;",
            "A:=0;B:=1;FOR I:=1 STEP 1 UNTIL 12 DO BEGIN T:=A+B;A:=B;B:=T END",
            "A=0.\nB=1.\nDO2I=1,12\nT=A+B\nA=B\n2B=T",
            144,
        ),
        (
            "newton",
            "INTEGER I;REAL A;",
            "A:=2;FOR I:=1 STEP 1 UNTIL 6 DO A:=(A+2/A)/2",
            "A=2.\nDO2I=1,6\n2A=(A+2./A)/2.",
            math.sqrt(2),
        ),
        (
            "bisect",
            "INTEGER I;REAL A,X,Y;",
            "X:=1;Y:=2;FOR I:=1 STEP 1 UNTIL 20 DO BEGIN A:=(X+Y)/2;IF A*A>2 THEN Y:=A ELSE X:=A END",
            "X=1.\nY=2.\nDO2I=1,20\nA=(X+Y)/2.\nIF(A*A>2.)Y=A\n2IF(A*A<2.)X=A",
            math.sqrt(2),
        ),
        (
            "integral",
            "INTEGER I;REAL A;",
            "A:=0;FOR I:=1 STEP 1 UNTIL 10 DO A:=A+(I-0.5)**2/1000",
            "A=0.\nDO2I=1,10\n2A=A+(I-0.5)**2/1000.",
            0.3325,
        ),
        (
            "derivative",
            "REAL A,H;",
            "H:=0.01;A:=(SIN(H)-SIN(-H))/(2*H)",
            "H=0.01\nA=(SIN(H)-SIN(-H))/(2.*H)",
            math.sin(0.01) / 0.01,
        ),
        (
            "ode",
            "INTEGER I;REAL A;",
            "A:=1;FOR I:=1 STEP 1 UNTIL 10 DO A:=A+0.1*A",
            "A=1.\nDO2I=1,10\n2A=A+0.1*A",
            1.1**10,
        ),
        (
            "interpolate",
            "REAL A,X;",
            "X:=3;A:=2+(X-1)*(12-2)/(5-1)",
            "X=3.\nA=2.+(X-1.)*(12.-2.)/(5.-1.)",
            7,
        ),
        (
            "matrix",
            "INTEGER I;REAL A;ARRAY X[1:2,1:2];",
            "X[1,1]:=1;X[1,2]:=2;X[2,2]:=4;A:=0;FOR I:=1 STEP 1 UNTIL 2 DO A:=A+X[1,I]*X[I,2]",
            "DIMENSION X(2,2)\nX(1,1)=1.\nX(1,2)=2.\nX(2,2)=4.\nA=0.\nDO2I=1,2\n2A=A+X(1,I)*X(I,2)",
            10,
        ),
        (
            "elimination",
            "REAL A,T;",
            "T:=3/2;A:=(13-T*8)/(2-T)",
            "T=3./2.\nA=(13.-T*8.)/(2.-T)",
            2,
        ),
        (
            "variance",
            "INTEGER I;REAL A;",
            "A:=0;FOR I:=1 STEP 1 UNTIL 5 DO A:=A+(I-3)**2;A:=A/5",
            "A=0.\nDO2I=1,5\n2A=A+(I-3)**2\nA=A/5.",
            2,
        ),
        (
            "gcd",
            "REAL A,B,T;",
            "A:=48;B:=18;L:T:=A-B*ENTIER(A/B);A:=B;B:=T;IF B>0 THEN GO TO L",
            "A=48.\nB=18.\n2T=A-B*ENTIER(A/B)\nA=B\nB=T\nIF(B>0.)GO TO2",
            6,
        ),
        (
            "lcg",
            "INTEGER I;REAL A;",
            "A:=1;FOR I:=1 STEP 1 UNTIL 5 DO BEGIN A:=5*A+1;A:=A-16*ENTIER(A/16) END",
            "A=1.\nDO2I=1,5\nA=5.*A+1.\n2A=A-16.*ENTIER(A/16.)",
            2,
        ),
    ]:
        yield Case("a-" + name, "a", algol(a, declarations), (answer,))
        yield Case("f-" + name, "f", fortran(f), (answer,))
    yield Case(
        "a-reference",
        "a",
        algol("A:=2;P(A)", "REAL A;PROCEDURE P(X);REAL X;X:=X*3;"),
        (6,),
    )
    yield Case(
        "a-switch",
        "a",
        algol("A:=1;GO TO S[2];L:A:=3;M:A:=A+1", "REAL A;SWITCH S:=L,M;"),
        (2,),
    )
    yield Case(
        "a-negative-index",
        "a",
        algol("X[-2]:=7;A:=X[-2]", "ARRAY X[-2:2];REAL A;"),
        (7,),
    )
    yield Case(
        "f-external",
        "f",
        fortran("EXTERNAL F\nA=F(2.)") + "$\nFUNCTION F(X)\nF=X*X\nRETURN\nEND$",
        (4,),
    )
    yield Case(
        "a-bounds", "a", algol("X[3]:=7;A:=X[3]", "ARRAY X[1:2];REAL A;"), error="0105"
    )
    yield Case(
        "f-bounds", "f", fortran("DIMENSION X(2)\nX(3)=2.\nA=X(3)"), error="0105"
    )
    yield Case("a-comment", "a", algol("COMMENT SAMPLE;A:=1"), (1,))
    yield Case("f-comment", "f", fortran("COMMENT SAMPLE\nA=1."), (1,))
    yield Case(
        "f-printer",
        "f",
        fortran("A=2.").replace("WRITE(7", "WRITE(6"),
        paper="0.200000E+01",
    )
    yield Case(
        "key-list",
        "a",
        algol("A:=2"),
        (2,),
        marker="!0010 LIST",
        keys="<DISPLAY><LIST>",
        paper="!0010 LIST",
    )
    yield Case(
        "key-edit-delete",
        "a",
        algol("A:=2"),
        (2,),
        marker="!0001 EDIT",
        keys="<DISPLAY><EDIT><DELETE>",
    )
    yield Case(
        "key-again",
        "a",
        algol("A:=2"),
        (2,),
        marker="!0017 STOP",
        keys="<DISPLAY><RUN><DISPLAY>",
    )
    for size in [1, 2, 9, 10, 99, 100, 255, 256, 257, 511]:
        yield Case(
            f"a-bound-{size}",
            "a",
            algol(f"X[{size}]:=7;A:=X[{size}]", f"ARRAY X[1:{size}];REAL A;"),
            (7,),
        )
    for size in [513, 899]:
        yield Case(
            f"f-wide-{size}",
            "f",
            fortran(f"DIMENSION X({size})\nX({size})=7.\nA=X({size})"),
            (7,),
            ram=8,
        )
    for ram in [4, 8]:
        yield Case(
            f"f-capacity-{ram}",
            "f",
            fortran("DIMENSION X(999)\nX(999)=7.\nA=X(999)"),
            marker="!0013 TOO BIG",
            ram=ram,
        )
    for lang in "af":
        for i, (text, val) in enumerate(
            [
                ("2.**(-1)", 0.5),
                ("2.**(-2)", 0.25),
                ("(-2.)**(-3)", -0.125),
                ("2.**(-0.5)", math.sqrt(0.5)),
                ("1./2.**3", 0.125),
            ]
        ):
            yield Case(f"{lang}-power-{i}", lang, expression(lang, text), (val,))
    # The first diagnostic is the oracle. Later contacts may still reach
    # the editor and trigger additional diagnostics.
    for i, (statement, error) in enumerate(
        [
            ("REAL A;REAL A;A:=1", "0052"),
            ("GO TO L", "0076"),
            ("INTEGER I;I:=1/0", "0115"),
            ("BOOLEAN B;B:=1", "1700"),
            ("REAL X;X:=TRUE", "2060"),
            ("ARRAY X[4:1];X[1]:=1", "0105"),
            ("ARRAY X[1:2];X[1,2]:=1", "2376"),
            ("SWITCH S:=L,M;GO TO S[3];L:GO TO M;M:", "0103"),
            ("REAL A;A:=1;A:=A[1]", "2362"),
            ("REAL A;A:=SIN(1,2)", "2245"),
            ("REAL PROCEDURE P(X);REAL X;P:=X;P(1,2)", "3725"),
            ("A:=3", "0050"),
        ]
    ):
        yield Case(f"a-diagnostic-{i}", "a", f"BEGIN\n{statement}\nEND", error=error)
    for i, (statement, error) in enumerate(
        [
            ("READ(6)A", "3335"),
            ("WRITE(8,1)A", "3350"),
            ("GO TO9", "0076"),
            ("RETURN", "0076"),
            ("CALL F(A)", "0074"),
            ("COMMON A\nCOMMON A\nA=2.", "0052"),
            ("DIMENSION X(0)\nA=1.", "0013"),
            ("A=X(1)", "0074"),
            ("I=1\nI(2)=1\nA=1.", "2362"),
            ("A=1\n2A=2\n2A=3", "0064"),
            ("A=1\nDO5I=1,2", "3503"),
            ("A=2\nWRITE(7,3)A", "0076"),
            ("A=1E999", "0114"),
            ("A=0.1E-999", "0127"),
        ]
    ):
        yield Case(f"f-diagnostic-{i}", "f", fortran(statement), error=error)
    # Reduced from the translator/editor campaign. Keep control contacts
    # separate from source so the first rejected input can be replayed.
    for i, (lang, body, err) in enumerate(
        [
            ("f", "INTEGER A=2", "2640"),
            ("f", "GO TO(X)", "3561"),
            ("f", "X(X)", "3225"),
            ("a", "LABEL", "0541"),
            ("a", "PROCEDURE X", "1037"),
            ("a", "BOOLEAN A:=2", "0462"),
            ("a", "ВЫВОД(1", "1525"),
            ("a", "END1", "0227"),
            ("a", "ВЫВОД((X)", "0050"),
        ]
    ):
        prefix = "BEGIN" if lang == "a" else "PROGRAM"
        yield Case(f"{lang}-syntax-{i}", lang, f"{prefix}\n{body}\nEND", error=err)
    for i, (keys, err) in enumerate(
        [
            ("?", "0111"),
            (".", "0110"),
            ("<CHAR>", "0031"),
            ("1234567890123456789", "0113"),
            ("1E", "0112"),
        ]
    ):
        yield Case(
            f"a-input-error-{i}",
            "a",
            algol("ВВОД(A)"),
            error=err,
            keys="<DISPLAY>" + keys + " ",
        )
    for i, (keys, err) in enumerate(
        [
            ("<ERASE><TAPE>", "0143"),
            ("<DEBUG><DELETE>", "0265"),
            ("<EDIT>1<LINE>", "0023"),
            ("<RECALL><EDIT>", "0265"),
            ("<RECALL><DELETE>", "0265"),
        ]
    ):
        yield Case(f"cold-editor-{i}", "cold", "", error=err, keys=keys)
    for i, (keys, err) in enumerate(
        [
            ("<TRAN>1<LINE>", "0265"),
            ("<DEBUG>1<LINE>", "0032"),
            ("<TRAN><DELETE>", "0265"),
            ("<RECALL><DELETE>", "0027"),
            ("<ERASE><LINE>", "0030"),
            ("<D-RUN>1<LINE>", "0032"),
        ]
    ):
        yield Case(
            f"a-editor-{i}", "a", algol("A:=2"), error=err, keys="<DISPLAY>" + keys
        )
    # Distinct coverage witnesses from the first 768 generated expressions.
    for c in candidates(1256, 768):
        if int(c.name.split("-")[-1]) in (99, 767, 673, 600, 40, 580, 322):
            yield c
    for lang in "af":
        for name, fn in FUNCTIONS.items():
            for i, arg in enumerate([0.5, 0.875]):
                term = f"{name}({arg})"
                src = (
                    fortran("A=" + term, "E18.12")
                    if lang == "f"
                    else algol("A:=" + term)
                )
                yield Case(
                    f"{lang}-double-{name.lower()}-{i}",
                    lang,
                    src,
                    (fn(arg),),
                    keys="<D-RUN><DISPLAY>",
                )
    yield Case("f-common-integer", "f", fortran("COMMON I(3)\nI(1)=5\nA=I(1)"), (5,))
    yield Case("f-common-scalar", "f", fortran("COMMON A,B,C\nB=3.\nA=B"), (3,))
    yield Case("f-format-read", "f", fortran("READ(5,2)A\n2FORMAT(F5.2)"), error="3337")
    yield Case(
        "a-recursion",
        "a",
        algol(
            "A:=F(4)",
            "REAL A;REAL PROCEDURE F(N);VALUE N;INTEGER N;F:=IF N=0 THEN 1 ELSE N*F(N-1);",
        ),
        error="2251",
    )
    yield Case(
        "a-debug", "a", algol("A:=2+3"), marker="A=5.00000)", keys="<DEBUG><DISPLAY>"
    )
    yield Case(
        "f-debug",
        "f",
        fortran("A=2+3"),
        marker="A  0.500000E+01",
        keys="<DEBUG><DISPLAY>",
    )
    yield Case(
        "f-trace",
        "f",
        fortran("A=2+3"),
        marker="0.500000E+01 1",
        keys="<TRACE><DISPLAY>",
    )
    yield Case(
        "a-debug-loop",
        "a",
        algol("A:=0;FOR I:=1 STEP 1 UNTIL 2 DO A:=A+I", "INTEGER I;REAL A;"),
        marker="A=3.00000)",
        keys="<DEBUG><DISPLAY><DISPLAY>",
    )
    yield Case(
        "f-debug-array",
        "f",
        fortran("DIMENSION X(3)\nX(2)=3.\nA=X(2)"),
        marker="A  0.300000E+01",
        keys="<DEBUG><DISPLAY><DISPLAY>",
    )
