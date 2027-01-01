"""Numerical FAST checked on the actual native instruction stream."""

import math
import operator
import random
import unittest

from tools.fast.compiler import Compiler
from tools.fast.runtime import ADDR, run
from tools.fast.numeric import decode, encode
from tools.fast.projects import build
from tools.circuit_library import window


def trunc(a, b):
    return abs(a) // abs(b) * (-1 if (a < 0) != (b < 0) else 1)


OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": trunc,
    "mod": lambda a, b: a - trunc(a, b) * b,
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}


def wrap(n, bits):
    half = 1 << bits - 1
    return (n + half) % (2 * half) - half


def low(n):
    return wrap(n, 8)


class Numeric(unittest.TestCase):
    def test_signed_pairs(self):
        src = "".join(f"byte out{i}[256]\n" for i in range(len(OPS)))
        src += "proc main(x: sbyte)\nfor i=255 downto 0\nsbyte y=sbyte(i)\n"
        for i, op in enumerate(OPS):
            guarded = op in ("/", "mod")
            if guarded:
                src += "if y!=0\n"
            src += f"out{i}[i]=byte(x {op} y)\n"
            if guarded:
                src += "end\n"
        c = Compiler(src + "end\nend")
        for a in range(-128, 128):
            _, ram, _ = run(c, [a])
            for i, (op, fn) in enumerate(OPS.items(), 1):
                expected = bytes(
                    fn(a, b) & 255 if b or op not in ("/", "mod") else 0
                    for b in [*range(128), *range(-128, 0)]
                )
                self.assertEqual(ram[256 * i : 256 * (i + 1)], expected, (a, op))

    def test_wide(self):
        rng = random.Random(1256)
        for t, bits in [("integer", 16), ("long", 32), ("fixed", 32)]:
            high = 1 << (bits - 1)
            scale = 65536 if t == "fixed" else 1
            cases = [
                (-high, -1),
                (-high, high - 1),
                (high - 1, 2),
                (-17, 5),
                (21, -6),
                (-1, -high),
                (0, 1),
                (255, 256),
                (1, 1),
            ]
            cases.extend(
                (rng.randrange(-high, high), rng.randrange(-high, high) or 1)
                for _ in range(7)
            )
            for op, fn in OPS.items():
                out = t if op in ("+", "-", "*", "/", "mod") else "bool"
                for opt in (0, 1, 2, "s"):
                    c = Compiler(
                        f"proc main(x: {t},y: {t}): {out}\nreturn x {op} y\nend", opt
                    )
                    for a, b in cases:
                        args = [decode(t, x % (2 * high)) for x in (a, b)]
                        want = (
                            trunc(a * b, scale)
                            if op == "*"
                            else trunc(a * scale, b)
                            if op == "/"
                            else fn(a, b)
                        )
                        actual = run(c, args)[0]["result"]
                        if out == "fixed":
                            actual = encode(t, actual)
                        self.assertEqual(
                            actual % (2 * high), want % (2 * high), (t, op, opt, a, b)
                        )

    def test_operations(self):
        for opt in (0, 1, 2, "s"):
            for expr, want in [
                ("x / 3 + x / 5", -1145324611),
                ("x shr 31", -1),
                ("x shr 40", -1),
                ("x shl 1", 0),
                ("max(x,-7)", -7),
                ("min(x,0)", -2147483648),
                ("abs(x)", -2147483648),
            ]:
                c = Compiler(f"proc main(x: long): long\nreturn {expr}\nend", opt)
                self.assertEqual(run(c, [-2147483648])[0]["result"], want, (expr, opt))
            c = Compiler("proc main(x: long): long\nreturn isqrt(x)\nend", opt)
            with self.assertRaisesRegex(ValueError, "negative square root"):
                run(c, [-1])
            for x in (0, 1, 2, 65536, 2147483647):
                self.assertEqual(run(c, [x])[0]["result"], math.isqrt(x))
            for expr, out, want in [
                ("x/2", "fixed", "-0.625"),
                ("x*0.5", "fixed", "-0.625"),
                ("x * -2", "fixed", "2.5"),
                ("integer(x)", "integer", -1),
                ("x * 100.25", "fixed", "-125.3125"),
                ("x / 0.001", "fixed", "-1260.30767822265625"),
                ("fixed(integer(x))", "fixed", "-1"),
            ]:
                c = Compiler(f"proc main(x: fixed): {out}\nreturn {expr}\nend", opt)
                self.assertEqual(run(c, ["-1.25"])[0]["result"], want, (expr, opt))

    def test_exact(self):
        for value, text in [
            (0, "0"),
            (1, "0.0000152587890625"),
            (2**32 - 1, "-0.0000152587890625"),
            (2**31, "-32768"),
            (2**31 - 1, "32767.9999847412109375"),
        ]:
            self.assertEqual(decode("fixed", value), text)
            self.assertEqual(encode("fixed", text), value)
        self.assertEqual(encode("fixed", "-0.00001525878906249999"), 0)
        for expr in ("1.5", "x / 0"):
            with self.assertRaises(ValueError):
                Compiler(f"proc main(x: integer,y: byte): integer\nreturn {expr}\nend")
        with self.assertRaisesRegex(ValueError, "division by zero"):
            run(Compiler("proc main(x: fixed): fixed\nreturn 1 / x\nend"), ["0"])

    def test_assembly(self):
        spec = dict(
            entry="main.fast",
            args=["-1.25"],
            files={
                "main.fast": "extern proc pass(x: fixed): fixed\nproc main(x: fixed): fixed\nreturn pass(x)\nend",
                "lib.asm": ".proc pass\n.param x,fixed,B0,B1,B2,B3\n.result fixed,B0,B1,B2,B3\n RET\n.endproc",
            },
        )
        r = build(spec)
        self.assertEqual(r["debug"]["frames"]["main"]["resultType"], "fixed")
        self.assertEqual(list(r["debug"]["initial"].values()), [0, 192, 254, 255])

    def test_numbers_below_zero(self):
        """They are as wide as the operation or the destination, and so are names."""
        head = "const five = -5\nconst far = -300\nconst big = 40000\n"
        head += "proc same(n: word): word\nreturn n\nend\n"
        cases = {
            "-5": -5,
            "five": -5,
            "x + -5": 995,
            "five + x": 995,
            "x * five": -5000,
            "same(-5)": -5,
            "same(far)": -300,
            "word(five)": -5,
            "max(x, five)": 1000,
            "- -300": 300,
            "-five": 5,
            "big + far": 39700,
            "(x < five) + (far == x) * 2": 0,
            "word(byte(five))": 251,
            "word(integer(far) / 7)": -42,
            "word(integer(five) + 2)": -3,
        }
        for opt in (0, 1, 2):
            for text, wanted in cases.items():
                with self.subTest(text, opt=opt):
                    source = f"{head}proc main(x: word): word\nreturn {text}\nend\n"
                    c = Compiler(source, opt=opt)
                    self.assertEqual(run(c, [1000])[0]["result"], wanted & 65535)

    def test_fixed(self):
        """Products and quotients lose what stands behind the last bit, and wrap."""
        rng = random.Random(1256)
        ends = [-(2**31), 1 - 2**31, -65536, -257, -1, 0, 1, 255, 65535, 2**31 - 1]
        pairs = [(a, b) for a in ends for b in ends]
        for _ in range(80):
            # Small numbers and those with few digits as well
            pairs.append([wrap(rng.getrandbits(rng.randrange(1, 33)), 32) for _ in "ab"])
        for op, want in [
            ("*", lambda a, b: trunc(a * b, 65536)),
            ("/", lambda a, b: trunc(a * 65536, b)),
        ]:
            c = Compiler(f"proc main(a: fixed, b: fixed): fixed\nreturn a {op} b\nend")
            for x, y in pairs:
                if op == "/" and not y:
                    continue
                got = run(c, [decode("fixed", n % 2**32) for n in (x, y)])[0]["result"]
                self.assertEqual(got, decode("fixed", want(x, y) % 2**32), (op, x, y))

    def test_numbers_alone(self):
        """A step between two numbers gives what the program would work out."""
        rng = random.Random(1256)
        for kind, scale in ("fixed", 65536), ("long", 1):
            rows = []
            for _ in range(25):
                a, b = (wrap(rng.getrandbits(rng.randrange(8, 33)), 32) or 3 for _ in "ab")
                x, y = (str(decode(kind, n % 2**32)) for n in (a, b))
                if kind == "fixed":
                    x, y = (n if "." in n else n + ".0" for n in (x, y))
                want = {
                    "+": a + b,
                    "-": a - b,
                    "*": trunc(a * b, scale),
                    "/": trunc(a * scale, b),
                    "mod": a - trunc(a, b) * b,
                }
                rows += [(f"({x}) {op} ({y})", n) for op, n in want.items()]
            for text, n in rows:
                with self.subTest(kind=kind, text=text):
                    c = Compiler(f"proc main(): {kind}\nreturn {text}\nend")
                    got = run(c, [])[0]["result"]
                    self.assertEqual(got, decode(kind, n % 2**32))

    def test_shared_fixed(self):
        """Products in several procedures take one routine, which keeps their variables."""
        source = """fixed total = 1
proc area(r: fixed): fixed
    fixed square = r * r
    total *= square
    return square * 3.1416
end
proc main(x: fixed): fixed
    fixed y = area(x) + area(x + 1) * x / area(2)
    return y * total - x
end
"""
        once = sum(map(bool, Compiler(source).kind))
        twice = source.replace("return y * total", "y *= x\nreturn y * total")
        # One more product takes its operands and its result to the routine and back.
        self.assertLess(sum(map(bool, Compiler(twice).kind)) - once, 60)

        def times(a, b):
            return trunc(a * b, 65536)

        x, one, pi = 98304, 65536, int(encode("fixed", "3.1416"))
        area = [times(times(r, r), pi) for r in (x, x + one, 2 * one)]
        y = area[0] + trunc(times(area[1], x) * 65536, area[2])
        total = one
        for r in (x, x + one, 2 * one):
            total = times(total, times(r, r))
        want = times(y, total) - x
        for opt in (0, 1, 2, "s"):
            got = run(Compiler(source, opt), ["1.5"])[0]["result"]
            self.assertEqual(got, decode("fixed", want % 2**32), opt)

    def test_narrow_quotient(self):
        """A conversion that keeps few bytes of a quotient gives the same as all of it."""
        rng = random.Random(1256)
        for kind, bits in ("byte", 8), ("sbyte", 8), ("integer", 16), ("word", 16):
            for divisor in 1, 2, 256, 4096, -16, 3:
                c = Compiler(
                    f"proc main(x: long): {kind}\nreturn {kind}(x / {divisor})\nend"
                )
                for _ in range(6):
                    x = wrap(rng.getrandbits(32), 32)
                    n = trunc(x, divisor) % 2**bits
                    if kind in ("sbyte", "integer"):
                        n = wrap(n, bits)
                    self.assertEqual(run(c, [x])[0]["result"], n, (kind, divisor, x))

    def test_product_of_integers(self):
        """A product of widened integers equals that of the wide values."""
        rng = random.Random(1256)
        values = [-32768, -32767, -1, 0, 1, 255, 256, 32767]
        pairs = [(a, b) for a in values for b in values]
        pairs += [[rng.randrange(-32768, 32768) for _ in "ab"] for _ in range(40)]
        for expr, want in [
            ("long(x) * long(y)", lambda x, y: x * y),
            ("long(x) * long(x) + long(y)", lambda x, y: x * x + y),
            ("long(x) * y - long(sbyte(y)) * x", lambda x, y: x * (y - low(y))),
            ("long(x) * long(y) / 4096", lambda x, y: trunc(x * y, 4096)),
            ("long(x) * long(x + y)", lambda x, y: x * wrap(x + y, 16)),
            ("long(word(y)) * long(x)", lambda x, y: y % 65536 * x),
        ]:
            source = "proc main(x: integer, y: integer): long\n"
            c = Compiler(source + f"return {expr}\nend")
            for x, y in pairs:
                got = run(c, [x, y])[0]["result"]
                self.assertEqual(got, wrap(want(x, y), 32), (expr, x, y))

    def test_circuit(self):
        for op, expected in [("*", -40960), ("/", -163840)]:
            c = Compiler(
                f"proc main(): fixed\nfixed x=-1.25\nfixed y=0.5\nreturn x {op} y\nend"
            )
            timing, _, _ = run(c)
            rows = window(
                bytes(c.data + c.kind), 1, timing["instructions"] + 1, trainer=False
            )
            last = {int(r[2], 16): int(r[3], 16) for r in rows if r[0] == b"w"}
            self.assertEqual(
                bytes(last[ADDR[k]] for k in c.result),
                expected.to_bytes(4, "little", signed=True),
            )
