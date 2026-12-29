"""One-connector executable memory, independently interpreted by the C CPU."""

from pathlib import Path
import unittest

from tools.fast.projects import build
from tools.fast.runtime import execute, read
from tools.fast.mandelbrot import grid
from tools.fast.trace import compare
from tools.fast.cassette import unpack
from tools.fast.targets import CARD


def image(name, text, **options):
    return build(dict(entry=name, files={name: text}, target="unharvard", **options))


def boot(project, tape=None):
    debug = project["debug"]
    return execute(
        project["bytes"],
        project["kind"],
        bytearray(debug["kib"] * 1024),
        8192,
        debug["done"],
        boot=debug,
        tape=tape,
    )[1]


class Slot(unittest.TestCase):
    def test_trace(self):
        project = image(
            "patch.asm", Path("examples/fast/projects/patch.asm").read_text()
        )
        report = compare(project, 12000)
        self.assertIsNone(report["firstDifference"])
        self.assertIn(8192, report["pcs"])
        self.assertEqual(report["pcs"][-1], project["debug"]["done"])

    def test_upper_half(self):
        """A tape of more than sixteen pages runs code above $2FFF."""
        source = """.org $2000
DISPATCH $30
.byte 0
.org $20ff
.byte 1
.org $3000
ADDI 42
ST B0
done: JMP done
.org $30ff
.byte 1"""
        project = image("a.asm", source)
        tape = bytes(project["debug"]["tape"])
        self.assertEqual(tape[9], 17)
        self.assertEqual(boot(project, tape)[32], 42)
        report = compare(project, 170000)
        self.assertIsNone(report["firstDifference"])
        self.assertIn(0x3000, report["pcs"])

    def test_data_ram(self):
        """The last page of every size works, and the monitor boots beside it."""
        for kib in CARD.ram:
            pages = min(4 * kib, 256) - 1
            source = f"""byte cells[256]
proc main(): byte
    page p = {pages}
    p[255] = 40
    cells[0] = 2
    byte a = p[255]
    return a + cells[0]
end
"""
            with self.subTest(kib):
                project = image("a.fast", source, kib=kib)
                ram = boot(project, bytes(project["debug"]["tape"]))
                result = project["debug"]["frames"]["main"]["result"]
                self.assertEqual(len(ram), 1024 * kib)
                self.assertEqual(read(ram, result), 42)
                self.assertEqual(ram[256 * pages + 255], 40)
                if kib <= 8:
                    report = compare(project, 12000)
                    self.assertIsNone(report["firstDifference"])
                    self.assertIn(project["debug"]["done"], report["pcs"])
        with self.assertRaisesRegex(ValueError, "invalid RAM size"):
            image("a.fast", source, kib=6)

    def test_patch(self):
        src = Path("examples/fast")
        files = {
            p.name: p.read_text()
            for p in (src / "projects/slot.fast", src / "lib/p7-slot.asm")
        }
        project = build(dict(entry="slot.fast", files=files, target="unharvard"))
        self.assertEqual(
            read(boot(project), project["debug"]["frames"]["main"]["result"]), 42
        )
        with self.assertRaisesRegex(ValueError, "P7TOKEN"):
            build(dict(entry="slot.fast", files=files))

    def test_grid(self):
        project = image(
            "m.fast", Path("examples/fast/projects/mandelbrot.fast").read_text()
        )
        direct = boot(project)
        self.assertEqual(direct[256:768], grid())
        self.assertEqual(
            boot(project, bytes(project["debug"]["tape"]))[256:768], grid()
        )
        self.assertEqual(project["link"]["capacity"], 8192)

    def test_bounds(self):
        source = ".org $2000\nADDI 42\nST B0\ndone: JMP done\n.org $3fff\n.byte $aa"
        project = image("a.asm", source)
        self.assertEqual(boot(project)[32], 42)
        tape = bytes(project["debug"]["tape"])
        self.assertEqual(boot(project, tape)[32], 42)
        with self.assertRaisesRegex(ValueError, "rejected"):
            boot(project, tape[:-256])
        for i in (0, 4, 5, 7, 9, 10, 256):
            data = bytearray(project["debug"]["tape"])
            data[i] ^= 1
            with self.assertRaises(ValueError):
                unpack(data)
            with self.assertRaisesRegex(ValueError, "rejected"):
                boot(project, data)
        with self.assertRaisesRegex(ValueError, "out of range"):
            image("a.asm", source.replace("3fff", "4000"))
