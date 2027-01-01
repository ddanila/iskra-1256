"""Differential checks for FAST optimizations and page layout decisions."""

import random
import unittest
from tools.circuit_library import window
from tools.credits import strip
from tools.fast.bench import EX
from tools.fast.compiler import Compiler
from tools.fast.projects import build
from tools.fast.runtime import ADDR, run, execute
from tools.fast.search import main as verify_rules


class Optimizer(unittest.TestCase):
    def compare(self, source, inputs):
        variants = [Compiler(source, level) for level in (0, 1, 2, "s")]
        sizes = [sum(map(bool, c.kind)) for c in variants]
        self.assertEqual(sizes[-1], min(sizes))
        for args in inputs:
            values = []
            for c in variants:
                stats, ram, display = run(c, args)
                values.append((stats["result"], ram[256:], display))
            self.assertTrue(all(v == values[0] for v in values), args)

    def test_temporary_cells(self):
        """A value that goes straight into a comparison needs no cell of its own."""
        source = """byte v[256]
proc main(a: byte, b: byte): byte
    byte i = a
    page p = v
    p[i] = b
    if p[i] < a
        return byte(word(p[i]) * 5 shr 2)
    end
    return p[i]
end"""
        made = Compiler(source)
        self.assertTrue(any("temporary cells" in d for d in made.decisions))
        self.compare(source, [[0, 0], [9, 3], [3, 9], [255, 254], [200, 200]])

    def test_loops(self):
        rng = random.Random(1256)
        for name, inputs in [
            ("fibonacci", [[i] for i in [0, 1, 2, 3, 11, 12, 23, 254, 255]]),
            (
                "gcd",
                [[1, 255], [255, 1], [9, 9]]
                + [[rng.randrange(1, 256), rng.randrange(1, 256)] for _ in range(24)],
            ),
            ("sieve", [[i] for i in [0, 1, 2, 3, 4, 126, 127]]),
        ]:
            self.compare((EX / f"{name}.fast").read_text(), inputs)

    def test_circuit_rotation_and_subtraction(self):
        # Encode initial values in the ROM so both models start with cold RAM.
        for name, params, expected in [
            ("fibonacci", ["n = 9"], 34),
            ("gcd", ["a = 119", "b = 34"], 17),
        ]:
            source = strip((EX / f"{name}.fast").read_text())
            source = (
                "proc main(): byte\n"
                + "".join("byte " + v + "\n" for v in params)
                + source.split("\n", 1)[1]
            )
            c = Compiler(source)
            timing, _, _ = execute(
                c.data, c.kind, bytearray(4096), 0, c.symbols["DONE"]
            )
            rows = window(
                bytes(c.data + c.kind), 1, timing["instructions"], trainer=False
            )
            addr = ADDR[c.result[0]]
            self.assertEqual(
                [int(r[3], 16) for r in rows if r[0] == b"w" and int(r[2], 16) == addr][
                    -1
                ],
                expected,
            )

    def test_aliases_and_observable_stores(self):
        self.compare(
            """byte a[256]
proc main(n: byte): byte
byte count=0
for i=0 to n
    a[i]=n
    n=0
    count+=1
end
return count+i
end""",
            [[0], [3], [255]],
        )
        self.compare(
            """byte data[256]
proc main(n: byte): byte
data[n]=n
byte t=data[n]
if t>1
    data[n]=0
end
return t
end""",
            [[0], [1], [2], [255]],
        )
        self.compare(
            """proc main(n: byte): byte
const x=9
return x
end""",
            [[8]],
        )

    def test_random_pairs(self):
        rng = random.Random(42)
        for _ in range(8):
            k = rng.choice([2, 3, 252, 253, 254, 255])
            self.compare(
                f"""proc f(a: byte,b: byte): byte
return a + b
end
proc main(x: byte,y: byte): byte
byte result=f(x,y)
result*= {k}
return f(result,x)
end""",
                [[rng.randrange(256), rng.randrange(256)] for _ in range(4)],
            )

    def test_size_project(self):
        files = {"main.fast": (EX / "fibonacci.fast").read_text()}
        results = [
            build(dict(files=files, entry="main.fast", opt=v)) for v in [0, 1, 2, "s"]
        ]
        self.assertEqual(
            results[-1]["link"]["free"], max(r["link"]["free"] for r in results)
        )
        self.assertTrue(results[2]["debug"]["locations"])

    def test_rules(self):
        verify_rules()
