"""Differential checks for FAST optimizations and page layout decisions."""

import random
import unittest
from tools.circuit_library import window
from tools.credits import strip
from tools.fast.bench import EX
from tools.fast.compiler import Compiler
from tools.fast.layout import ROOM, Group, Layout
from tools.fast.ordering import arrange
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

    def test_repeated_loads(self):
        """A page number or an address that is still in its register is not loaded again, but it
        is after anything that may have changed it."""
        source = """byte one[16]
byte two[16]
proc touch(n: byte)
    two[n] = n
end
proc main(a: byte, b: byte): byte
    page p = one
    byte sum = 0
    for i = 0 to 7
        one[i] = a + i
        one[i + 8] = b
    end
    for i = 0 to 7
        sum += p[i]
        if p[i] > b
            p = two
        end
        p[i] = sum
        p[i] += one[i]
        if i == 5
            touch(i)
        end
        sum += p[i]
        p = one
    end
    repeat
        two[a and 15] = sum
        sum += two[a and 15] + 1
        b = b shr 1
    until b == 0
    return sum
end"""
        made = Compiler(source)
        self.assertTrue(any("repeated loads" in d for d in made.decisions))
        self.compare(source, [[0, 0], [1, 255], [200, 3], [255, 128], [7, 9]])

    def test_ends_of_loops(self):
        """A counter that nobody reads afterwards is counted before the comparison."""
        source = """byte v[256]
proc touch(n: byte)
    v[n] += n
end
proc main(a: byte, b: byte): byte
    for i = 0 to 99
        touch(i)
    end
    for i = 200 to 255
        touch(i)
    end
    for i = 250 to 255
        v[i] = a
        if i == b
            continue
        end
        v[i - 200] = i
    end
    for i = 3 to 254
        v[i] += b
        if i == a
            break
        end
    end
    for i = 20 to 29
        v[i] += i
    end
    for i = 200 to 255
        v[i] = v[i] xor b
    end
    byte n
    for n = 9 to 12
        v[n] = n
        if n == b
            break
        end
    end
    byte left = a
    while left > b
        left -= 1
        if left and 1
            continue
        end
        v[left] += left
        if left == 40
            break
        end
    end
    while left != 0
        left = left shr 1
        v[0] += 1
    end
    return v[0] + n
end"""
        made = Compiler(source)
        self.assertTrue(any("count before they compare" in d for d in made.decisions))
        self.compare(source, [[0, 0], [255, 0], [90, 11], [12, 12], [3, 252], [0, 255]])

    def test_words_moved_by_a_byte(self):
        """Nothing of a shift by 8 is left but the place of the bytes, whatever they go into."""
        source = """proc main(a: byte, b: byte): word
    word x = word(a) * 257 + b
    word y = word(b) * 300 + 7
    x += x shl 8
    y = (y shl 8) - (x shr 8)
    x = x shl 8 xor y
    y += x and 0xFF00
    x = (x shr 8) + (y shl 8) + y
    y -= y shl 8
    return x + y
end"""
        pairs = [[0, 0], [255, 255], [1, 128], [128, 1], [77, 200], [200, 77]]
        self.compare(source, pairs)

    def test_conditions_with_elements(self):
        """An element that cannot be out of range may be left unread, and one that can may not."""
        source = """record thing[16](kind: byte, size: word)
byte v[256]
proc main(a: byte, b: byte): byte
    v[a] = 3
    thing[b and 15].kind = a
    thing[b and 15].size = word(a) * b
    byte n = 0
    if v[a] == 3 and v[b] != 0
        n += 1
    end
    if thing[a and 15].kind == a or thing[a and 15].size > 900
        n += 2
    end
    if (v[b] and 1) and (a > b or v[byte(a + b)] == 0)
        n += 4
    end
    return n
end"""
        self.compare(source, [[0, 0], [5, 5], [5, 21], [90, 31], [31, 90], [255, 1]])

    def test_order_of_procedures(self):
        """All stay, and a loop that fits one page does not cross to another."""

        def body(name, before, inside):
            return [
                Group(1, [f"fn_{name}:"]),
                *(Group(1, ["ADD B0", "ST B1"]) for _ in range(before)),
                Group(1, [f"{name}_top:"]),
                *(Group(1, ["ADD B0", "ST B1"]) for _ in range(inside)),
                Group(1, [f"JMP {name}_top"]),
            ]

        bodies = {"main": [Group(1, ["fn_main:", "CALL fn_a", "CALL fn_b", "RET"])]}
        sizes = dict(a=(20, 70), b=(10, 65), c=(60, 20), d=(4, 30))
        bodies |= {name: body(name, *size) for name, size in sizes.items()}
        order = arrange(list(sizes), bodies, 5)
        self.assertEqual(sorted(order), sorted(sizes))
        crossing = []
        for names in (sizes, order):
            groups = bodies["main"] + [g for name in names for g in bodies[name]]
            layout = Layout(groups, {}, [ROOM] * 64, {}, 0)
            wide, labels, loc, *_ = layout.settle()
            self.assertLessEqual(layout.leaving(loc, labels), wide)
            crossing.append([op for i, j in wide if (op := groups[i].ops[j])[:3] == "JMP"])
        self.assertEqual(crossing[1], [])
        self.assertNotEqual(crossing[0], [])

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
