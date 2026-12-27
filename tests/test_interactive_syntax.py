"""FAST syntax laboratory, including raw keyboard and storage limits."""

import unittest

from tools.interactive.console_rom import TOKENS, build
from tools.interactive.controls import images, translate
from tools.interactive.examples import EXAMPLES, program
from tools.interactive.session import keys, session
from tools.interactive.syntax import machine
from tools.interactive.syntax.language import DIALECTS, Parser
from tools.interactive.syntax.samples import SAMPLES, source
from tools.interactive.syntax.study import bindings, edit, translated
from tools.interactive.workloads import kernels


def guest(*parts):
    return machine.session(
        b"".join(
            bytes(keys(s)) if s.startswith("<") else bytes(machine.contacts(s))
            for s in parts
        )
    )


class Syntax(unittest.TestCase):
    def test_lowering(self):
        bodies = {k: v[1] for k, v in EXAMPLES.items()} | {
            k.name: k.body for k in kernels()
        }
        self.assertEqual(set(SAMPLES), set(bodies))
        t, _ = images()
        for k, body in bodies.items():
            for d in DIALECTS:
                with self.subTest(sample=k, dialect=d):
                    text = source(k, d)
                    p = Parser(d).parse(text)
                    if d == "minimal":
                        ram, _ = translated(
                            machine.image()[1], bytes(machine.contacts(text))
                        )
                        self.assertEqual(
                            ram[512:1536], translate(t, p.compact())[512:1536]
                        )
                    p.slots = {name: slot for slot, name in bindings(k).items()}
                    self.assertEqual(
                        bytes(keys(p.compact())), bytes(keys(program(body)))
                    )

    def test_static(self):
        for d in DIALECTS:
            for k, expected in [("locals", "14"), ("nested", "30")]:
                p = Parser(d).parse(source(k, d))
                self.assertEqual(session(p.compact() + "<RUN>")[0].strip(), expected)
        p = Parser("systems").parse(
            "const stopAt = 0x1_0 / 4\nword n = 0\nfor i in 0..<stopAt {\n n += i\n}\nprint(n)"
        )
        self.assertEqual(session(p.compact() + "<RUN>")[0].strip(), "6")
        self.assertEqual(p.statements[0].line, 2)

    def test_precedence(self):
        p = Parser("minimal").parse(
            "// sum\nindex = 2\nindex *= 2 + 3\nprint index == 10\nprint true != false"
        )
        self.assertEqual(session(p.compact() + "<RUN>")[0].split(), ["1", "1"])
        p = Parser("basic").parse("10 input left, right\n20 print left + right")
        self.assertEqual(session(p.compact() + "<RUN>2\n3\n")[0].strip(), "5")

    def test_reject(self):
        for source_text in (
            "x = 2 +",
            "if 1\nend\nelse",
            "x = 1 2",
            "byte data[257]",
            "x = 65536",
            "const n = 3\nn = 5",
            "const n = 1/0",
            "proc test()\ncall test()\nend",
            "proc test(x)\nend\ncall test()",
            "x = 1\nif x = 1\nend",
            "byte x\nbyte x",
        ):
            with self.subTest(source=source_text), self.assertRaises(ValueError):
                Parser("minimal").parse(source_text)
        with self.assertRaises(ValueError):
            Parser("systems").parse("missing = 4")

    def test_raw_entry(self):
        # No text adapter, the guest sees letters and a single PRINT contact.
        data = (
            bytes(TOKENS[c] for c in "LEFT=5\n")
            + bytes([88])
            + bytes(TOKENS[c] for c in "LEFT\n")
            + bytes([38, 77])
        )
        out, ram, _, _ = machine.session(data)
        self.assertEqual(out.splitlines(), ["2 LEFT=5", "4 PRINT LEFT", "5"])
        self.assertEqual(ram[2560:2565], bytes([2, TOKENS["E"], 155, 5, 81]))

    def test_debug(self):
        out, _, _, _ = guest(
            "price=3\nprint price",
            "<BREAK>4\n<RUN>",
            "=price",
            "?price=7",
            "<LINE>4\n",
            "continue",
        )
        self.assertEqual(out.splitlines(), ["!4", "3", "4 PRINT PRICE", "7"])
        self.assertIn("?11 4", guest("n=1\nprint n/0", "<RUN>")[0])
        self.assertIn(
            "?9", guest("n=2\nprint n", "<BREAK>4\n<RUN>", "2 n=5", "continue")[0]
        )

    def test_reclaim(self):
        out, ram, _, _ = guest(
            "first=1\nsecond=2\n3 second+=first\n3\n2\nthird=3", "<LIST><RUN>"
        )
        self.assertEqual(out.splitlines(), ["4 SECOND=2", "6 THIRD=3"])
        self.assertEqual(machine.dictionary(ram), {"E": "third", "F": "second"})
        out, _, _, _ = guest(
            "name=8\nnamewide=3\nprint namewide-name\nprintable=4\nprint name", "<RUN>"
        )
        self.assertEqual(out.splitlines(), ["?12 8", "65531", "8"])

    def test_full(self):
        self.assertIn(
            "?13", guest("\n".join(f"{c}=1" for c in "abcdefghijklmnopqrstuvw"))[0]
        )
        self.assertIn("?4", guest("\n".join("n=" + "1" * 50 for _ in range(19)))[0])
        self.assertIn("?2", guest("x=" + "1" * 62)[0])
        self.assertIn("?1", guest("left -= right - 1")[0])
        self.assertEqual(
            guest("value=2", "<ERASE><MEM>")[0].strip(), "FREE 1020 CODE 1024 DATA 1024"
        )

    def test_packed(self):
        data = source("sum", "minimal")
        ram, stats = translated(machine.image()[1], bytes(machine.contacts(data)))
        self.assertEqual(255 - ram[127], 12)
        self.assertLessEqual(stats["entryTicks"], 547079 * 0.7)
        text = "".join(f"{i} x=x+1\n" for i in range(1, 145))
        out, ram, _, _ = guest(text + "144 larger=x+99\n145 x=x+1", "<LINE>144\n")
        self.assertEqual(out.splitlines(), ["?4 144", "?4 145", "144 X=X+1"])
        self.assertEqual(machine.dictionary(ram), {"E": "x"})
        self.assertLessEqual(ram[75], ram[127])
        out, ram, _, _ = guest(text.replace("x", "name"))
        self.assertEqual(out.strip(), "?4 144")
        self.assertEqual(machine.dictionary(ram), {"E": "name"})
        self.assertEqual(
            guest("word count = 2\ncount *= 6\ncount /= 3\nprint count", "<RUN>")[
                0
            ].strip(),
            "4",
        )

    def test_circuit(self):
        self.assertGreater(edit()["circuitSteps"], 10000)
        data, mask, names = machine.image()[1]
        self.assertEqual(len(data), 16384)
        self.assertLess(sum(map(bool, mask)), 16384)
        for k, pc in build()[1][2].items():
            if k.startswith("VM_"):
                self.assertEqual(names[k], pc)
