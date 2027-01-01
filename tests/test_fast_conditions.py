"""Conditions and element updates give the same answers at every level."""

import operator
import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.fast.compiler import Compiler
from tools.fast.runtime import run

COMPARE = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}
EDGES = (0, 1, 2, 4, 5, 127, 128, 129, 250, 251, 252, 254, 255)


def value(rng, depth=1):
    kind = rng.choice(["a", "b", "n", "sum", "less", "mask", "item"])
    if kind in "ab":
        return kind, lambda e: e[kind]
    k = rng.choice(EDGES)
    if kind == "n" or not depth:
        return str(k), lambda e: k
    x, f = value(rng, 0)
    if kind == "sum":
        return f"({x} + {k})", lambda e: f(e) + k
    if kind == "less":
        return f"({x} - b)", lambda e: (f(e) - e["b"]) & 65535
    if kind == "mask":
        return f"({x} and {k})", lambda e: f(e) & k
    return "v[a + 1]", lambda e: e["v"][(e["a"] + 1) & 255]


def condition(rng, depth):
    kind = rng.choice(["and", "or", "not", "test", "bits"]) if depth else "test"
    if kind in ("and", "or"):
        (x, f), (y, g) = (condition(rng, depth - 1) for _ in range(2))
        if kind == "and":
            return f"({x} and {y})", lambda e: f(e) and g(e)
        return f"({x} or {y})", lambda e: f(e) or g(e)
    if kind == "not":
        x, f = condition(rng, depth - 1)
        return f"(not {x})", lambda e: not f(e)
    x, f = value(rng)
    if kind == "bits":
        k = rng.choice(EDGES)
        sign = rng.choice(["==", "!="])
        return f"(({x} and {k}) {sign} 0)", lambda e: COMPARE[sign](f(e) & k, 0)
    y, g = value(rng)
    op = rng.choice(list(COMPARE))
    return f"({x} {op} {y})", lambda e: COMPARE[op](f(e), g(e))


class Conditions(unittest.TestCase):
    def compare(self, seed):
        rng = random.Random(seed)
        tests = [condition(rng, 3) for _ in range(6)]
        body = "".join(
            f"if {t}\nr += {1 << i}\nend\n" for i, (t, _) in enumerate(tests)
        )
        src = (
            "byte v[256]\nproc main(a: byte, b: byte): byte\n"
            f"byte r = 0\n{body}return r\nend"
        )
        programs = [Compiler(src, opt) for opt in range(3)]
        data = rng.randbytes(256)
        for a, b in [(rng.choice(EDGES), rng.choice(EDGES)) for _ in range(5)]:
            env = dict(a=a, b=b, v=data)
            want = sum(bool(f(env)) << i for i, (_, f) in enumerate(tests))
            for c in programs:
                ram = bytearray(4096)
                ram[256:512] = data
                got = run(c, [a, b], ram)[0]["result"]
                self.assertEqual(got, want, (seed, c.opt, a, b, src))

    def test_random(self):
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(self.compare, range(100)))

    def test_every_byte_pair_edge(self):
        for op, f in COMPARE.items():
            for k in (0, 1, 4, 5, 255):
                src = f"proc main(a: byte): byte\nif a {op} {k}\nreturn 1\nend\nreturn 0\nend"
                for opt in range(3):
                    c = Compiler(src, opt)
                    for a in EDGES:
                        got = run(c, [a])[0]["result"]
                        self.assertEqual(got, int(f(a, k)), (opt, a, op, k))

    def test_word_order(self):
        """Registers, page zero and constants, next to every place where a byte ends."""
        edges = (0, 1, 255, 256, 257, 4095, 4096, 32767, 32768, 65280, 65535)
        # Enough busy variables leave no register for the two.
        busy = [f"v{i}" for i in range(24)]
        fields = "".join(f"word {v} = {i}\n" for i, v in enumerate(busy))
        use = "".join(f"{v} += {v} + {v}\n" for v in busy)
        forms = [(k, "a", str(k)) for k in edges] + [(k, str(k), "a") for k in edges]
        forms += [(None, "a", "b"), (None, "b", "a")]

        def check(form):
            known, x, y = form
            tests = "".join(
                f"if {x} {op} {y}\nr += {1 << i}\nend\n" for i, op in enumerate(COMPARE)
            )
            for extra, used in (("", ""), (fields, use)):
                src = (
                    "proc main(a0: word, b0: word): byte\nbyte r = 0\n"
                    f"{extra}word a = a0\nword b = b0\n{used}{tests}return r\nend"
                )
                for opt in (1, 2):
                    c = Compiler(src, opt)
                    for a in edges:
                        for b in edges if known is None else (0,):
                            env = {"a": a, "b": b, str(known): known}
                            want = sum(
                                f(env[x], env[y]) << i
                                for i, f in enumerate(COMPARE.values())
                            )
                            got = run(c, [a, b])[0]["result"]
                            self.assertEqual(got, want, (opt, x, y, a, b, bool(extra)))

        with ThreadPoolExecutor(6) as pool:
            list(pool.map(check, forms))

    def test_side_effects_remain(self):
        # Logic evaluates both sides whenever a program could notice.
        src = """byte count
proc yes(): bool
    count += 1
    return true
end
proc main(a: byte): byte
    if a == 0 and yes()
        count += 10
    end
    if a == 1 or yes()
        count += 100
    end
    return count
end"""
        for opt in range(3):
            c = Compiler(src, opt)
            self.assertEqual(run(c, [1])[0]["result"], 102, opt)
            with self.assertRaisesRegex(ValueError, "division by zero"):
                run(
                    Compiler(
                        "proc main(a: byte): byte\nif a == 1 and 8 / a > 2\nreturn 1\n"
                        "end\nreturn 0\nend",
                        opt,
                    ),
                    [0],
                )

    def test_updates(self):
        src = """byte v[256]
byte far[8]
proc main(i: byte, x: byte): byte
    v[i] += x
    v[i + 1] -= x
    v[i + 1] += 250
    v[v[i]] -= 3
    far[i] = v[i] + 1
    far[i] += far[i]
    return v[i + 1] + far[i]
end"""
        for opt in range(3):
            for i, x in [(0, 5), (3, 255), (7, 0)]:
                v = [0] * 257
                v[i] = x
                v[i + 1] = (250 - x) & 255
                v[v[i]] = (v[v[i]] - 3) & 255
                want = (v[i + 1] + 2 * (v[i] + 1)) & 255
                got = run(Compiler(src, opt), [i, x])[0]["result"]
                self.assertEqual(got, want, (opt, i, x))

    def test_truth_values(self):
        source = """proc main(a: byte, b: byte): byte
    byte x = byte(a == 1 or b > 3)
    byte y = byte(a == 1 and b > 3)
    return x + y * 2
end"""
        for opt in (0, 1, 2):
            for a, b in ((1, 9), (1, 0), (0, 9), (0, 0)):
                want = (a == 1 or b > 3) + 2 * (a == 1 and b > 3)
                stats = run(Compiler(source, opt), [a, b])[0]
                self.assertEqual(stats["result"], want)


    def test_comparisons_as_numbers(self):
        """After arithmetic a comparison is a number, which NOT compares with 0."""
        for text, wanted in {
            "not ((a > 0) shl 3)": 0,
            "not ((a > 0) + (a > 0))": 0,
            "not -(a > 0)": 0,
            "not ((a > 0) + a)": 0,
            "not ((a > 9) * 6)": 1,
            "not (a > 0 and a < 9)": 0,
        }.items():
            for level in (0, 1, 2):
                with self.subTest(text, level=level):
                    source = f"proc main(a: byte): byte\nreturn {text}\nend\n"
                    stats = run(Compiler(source, level), [3])[0]
                    self.assertEqual(stats["result"], wanted)

    def test_number_beside_a_comparison(self):
        source = "proc main(a: byte): byte\nif a == 1 or a and 6\nreturn 1\nend\n"
        source += "return 0\nend\n"
        for level in (0, 1, 2):
            c = Compiler(source, level)
            for a in EDGES:
                got = run(c, [a])[0]["result"]
                self.assertEqual(got, int(a == 1 or a & 6 != 0), (level, a))


if __name__ == "__main__":
    unittest.main()
