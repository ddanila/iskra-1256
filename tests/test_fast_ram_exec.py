"""Both loading paths exercise the same portable functional machine."""

from pathlib import Path
import unittest
from tools.fast.projects import build
from tools.fast.runtime import execute
from tools.fast.mandelbrot import grid
from tools.fast.ram_exec import unpack


def project(text, entry="main.fast", **kw):
    return build(dict(entry=entry, files={entry: text}, target="ram-exec", **kw))


def boot(image, tape=None):
    debug = image["debug"]
    return execute(
        image["bytes"],
        image["kind"],
        bytearray(16384),
        8192,
        debug["done"],
        boot=debug,
        tape=tape,
    )


class RamExec(unittest.TestCase):
    def test_modified_edge_machine(self):
        from tools.fast.bus import SOURCE
        from tools.fast.trace import compare

        image = project(SOURCE, "start.asm")
        report = compare(image, 10000)
        self.assertIsNone(report["firstDifference"])
        self.assertIn(8192, report["pcs"])
        self.assertEqual(report["pcs"][-1], image["debug"]["done"])

    def test_grid(self):
        image = project(Path("examples/fast/projects/mandelbrot.fast").read_text())
        stats, ram, _ = boot(image)
        self.assertEqual(ram[256:768], grid())
        cold, after, _ = boot(image, bytes(image["debug"]["tape"]))
        self.assertEqual(after, ram)
        self.assertEqual(stats, cold)

    def test_loader(self):
        image = project(".org $2000\nADDI 42\nST B0\ndone: JMP done", "main.asm")
        tape = bytes(image["debug"]["tape"])
        self.assertEqual(boot(image, tape)[1][32], 42)
        for i in [0, 4, 5, 7, 9, 10, 256]:
            bad = bytearray(tape)
            bad[i] ^= 1
            with self.assertRaises(ValueError):
                unpack(bad)
            with self.assertRaisesRegex(ValueError, "cassette rejected"):
                boot(image, bad)
        with self.assertRaisesRegex(ValueError, "cassette rejected"):
            boot(image, tape[:-256])
        with self.assertRaisesRegex(ValueError, "16 KiB"):
            project("proc main()\nend", kib=8)
        with self.assertRaisesRegex(ValueError, "upper bank"):
            project("done: JMP done", "main.asm")
