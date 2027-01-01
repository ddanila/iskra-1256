"""Execute packed decimal code on the functional CPU."""

import operator
import random
import unittest

from tools.fast.compiler import Compiler
from tools.fast.runtime import ADDR, run
from tools.circuit_library import window
from tools.fast.numeric import decode, encode

MOD = 10**16


class DecimalTests(unittest.TestCase):
    def test_pairs(self):
        rng = random.Random(1256)
        pairs = [
            (0, 1),
            (MOD - 1, 1),
            (MOD - 1, MOD - 1),
            (1000000000000000, 9),
            (1, MOD - 1),
            (12345, 67),
        ]
        pairs.extend((rng.randrange(MOD), rng.randrange(1, MOD)) for _ in range(10))
        for op, fn in [
            ("+", operator.add),
            ("-", operator.sub),
            ("*", operator.mul),
            ("/", operator.floordiv),
            ("mod", operator.mod),
            ("<", operator.lt),
            ("==", operator.eq),
            ("add_carry", lambda a, b: a + b >= MOD),
            ("sub_borrow", operator.lt),
        ]:
            expr = f"a {op} b" if len(op) < 4 else f"{op}(a,b)"
            t = "decimal" if op in ("+", "-", "*", "/", "mod") else "bool"
            for opt in (0, 1, 2, "s"):
                c = Compiler(
                    f"proc main(a: decimal,b: decimal): {t}\nreturn {expr}\nend", opt
                )
                for a, b in pairs:
                    stats, ram, _ = run(c, [str(a), str(b)], bytearray([0x55] * 4096))
                    self.assertEqual(
                        int(stats["result"]), fn(a, b) % MOD, (opt, op, a, b)
                    )
                    self.assertEqual(ram[256:], bytes([0x55]) * 3840)
                if op in ("/", "mod"):
                    with self.assertRaisesRegex(ValueError, "division by zero"):
                        run(c, [1, 0])

    def test_arrays_casts_and_calls(self):
        for opt in (0, 1, 2, "s"):
            c = Compiler(
                """proc inc(x: decimal): decimal
return x+1
end
proc main(i: byte, x: word): word
decimal a[32]
a[i]=inc(decimal(x))
return word(a[i])
end""",
                opt,
            )
            for i in [0, 1, 31]:
                stats, ram, _ = run(c, [i, 65534])
                self.assertEqual(stats["result"], 65535)
                # Each byte of an element has 32 places of its own.
                self.assertEqual(
                    ram[256 + i : 512 : 32], bytes.fromhex("3555060000000000")
                )
            with self.assertRaisesRegex(ValueError, "range error"):
                run(c, [0, 65535])

    def test_edge_model(self):
        for expression, expected in [("9999999999999999 + 1", 0), ("0 - 1", MOD - 1)]:
            c = Compiler(f"proc main(): decimal\nreturn {expression}\nend")
            timing, _, _ = run(c)
            rows = window(
                bytes(c.data + c.kind), 1, timing["instructions"] + 1, trainer=False
            )
            last = {int(r[2], 16): int(r[3], 16) for r in rows if r[0] == b"w"}
            self.assertEqual(
                bytes(last[ADDR[k]] for k in c.result),
                encode("decimal", expected).to_bytes(8, "little"),
            )

    def test_encoding(self):
        self.assertEqual(
            decode("decimal", encode("decimal", str(MOD - 1))), str(MOD - 1)
        )
        for n in [MOD, -1, "1.0", True]:
            with self.assertRaises(ValueError):
                encode("decimal", n)
        with self.assertRaises(ValueError):
            decode("decimal", 0x1A)
        c = Compiler("proc main(): decimal\nreturn 9999999999999999+1\nend")
        self.assertEqual(run(c)[0]["result"], "0")
